import streamlit as st
import subprocess
import pandas as pd
import os
import altair as alt
import uuid
import io
from filelock import FileLock
from PIL import Image, ImageDraw

# --- Setup Storage ---
LEADERBOARD_FILE = "leaderboard.csv"
LOCK_FILE = "leaderboard.lock"
with FileLock(LOCK_FILE):
    if not os.path.exists(LEADERBOARD_FILE):
        pd.DataFrame(columns=["Student Name", "Score", "Stop Distance (m)", "Time (frames)", "Status"]).to_csv(LEADERBOARD_FILE, index=False)

st.set_page_config(page_title="KMUTNB C-AI Challenge", layout="centered")
st.title("🏎️ KMUTNB: Autonomous Braking Challenge")

with st.expander("💡 View Physics Hints & Scoring Rules"):
    st.markdown("""
    **How to get a high score:**
    Your score depends on reaching the wall **quickly** (taking fewer frames) and stopping **as close to it as possible** without crashing. 

    **Simulation Physics:**
    * **Max Velocity:** `15.0` px/frame
    * **Braking Deceleration:** `-2.0` px/frame²

    **Kinematic Formula:**
    You can use the stopping distance formula $v_f^2 = v_i^2 + 2ad$ to calculate exactly when your AI needs to initiate the `BRAKE` command.

    **Pro-Tip (Interleaving):** 
    Because the simulation applies physics in discrete "frames," calculating a single braking point will likely leave a small safety gap. To close that gap and maximize your Score, you can **pump the brakes**! By interleaving `GO` and `BRAKE` commands, the car will dynamically accelerate and decelerate, allowing you to creep dangerously close to the wall! 
    """)

# --- Main App ---
name = st.text_input("Enter Student Name (e.g., Ruslee_S):")
uploaded_file = st.file_uploader("Upload logic.c", type=["c"])

if uploaded_file and name:
    with st.expander("📄 View Uploaded Code"):
        st.code(uploaded_file.getvalue().decode("utf-8", errors="replace"), language="c")

    session_id = str(uuid.uuid4())
    temp_c = f"temp_{session_id}.c"
    logic_bin = f"./logic_{session_id}"

    with open(temp_c, "wb") as f: f.write(uploaded_file.getbuffer())
    subprocess.run(["gcc", temp_c, "-o", logic_bin])

    frames = []
    car_x = 50.0
    wall_x = 450
    status = "RUNNING"
    final_dist = 0

    st.write(f"### Running Simulation for {name}...")

    velocity = 15.0      # pixels per frame
    deceleration = 2.0   # slowing down rate per frame

    velocities = []
    accelerations = []
    positions = []

    for i in range(100): # Physics loop
        dist = float(wall_x - (car_x + 60))
        
        current_acc = 0.0
        
        # Always query logic to allow Brake Interleaving (Pumping)
        proc = subprocess.run([logic_bin], input=f"{dist}\n1\n", capture_output=True, text=True, timeout=1)
        command = proc.stdout.strip().upper()
        
        if "BRAKE" in command:
            if velocity > 0:
                current_acc = -deceleration
                if velocity + current_acc < 0:
                    current_acc = -velocity
        elif "GO" in command:
            if velocity < 15.0:
                current_acc = 1.0 # Engine acceleration returns to max speed gradually
                if velocity + current_acc > 15.0:
                    current_acc = 15.0 - velocity
        
        velocity += current_acc
        
        if velocity <= 0:
            velocity = 0.0

        velocities.append(velocity)
        accelerations.append(current_acc)
        positions.append(car_x)

        # Apply velocity (inertia)
        car_x += velocity
        
        # Capture Frame
        img = Image.new("RGB", (500, 150), (40, 40, 40))
        draw = ImageDraw.Draw(img)
        draw.rectangle([car_x, 60, car_x + 60, 100], fill="cyan") # The Car
        draw.rectangle([wall_x, 20, wall_x + 10, 130], fill="red") # The Wall
        
        # --- Draw Distance Scale ---
        draw.line([0, 135, wall_x, 135], fill="white", width=1) # Base line for scale
        for d in range(10, wall_x + 1, 10):
            mark_x = wall_x - d
            if d % 50 == 0:
                draw.line([mark_x, 125, mark_x, 135], fill="white", width=2)
                draw.text((mark_x - 10, 137), str(d), fill="white")
            else:
                draw.line([mark_x, 130, mark_x, 135], fill="gray", width=1)

        frames.append(img)

        # Check conditions
        if car_x + 60 >= wall_x:
            status = "CRASHED"
            final_dist = 0
            
            # --- Draw Big Boom Explosion ---
            cx, cy = wall_x, 80
            boom_img = img.copy()
            boom_draw = ImageDraw.Draw(boom_img)
            
            # Outer blast (red/orange)
            for dx, dy, r in [(-20,-20,40), (10,-20,35), (-30,10,30), (20,20,45), (0,0,50)]:
                boom_draw.ellipse([cx+dx-r, cy+dy-r, cx+dx+r, cy+dy+r], fill="orange", outline="red")
            
            # Inner core (yellow)
            for dx, dy, r in [(-10,-10,20), (5,-15,25), (-20,5,15), (10,10,25), (0,0,30)]:
                boom_draw.ellipse([cx+dx-r, cy+dy-r, cx+dx+r, cy+dy+r], fill="yellow")

            # Append explosion heavily so the user has time to see it
            for _ in range(15):
                frames.append(boom_img)            
            
            break
        
        # Stop safely if velocity drops to 0 before wall
        if velocity <= 0:
            status = "SAFE"
            final_dist = float(wall_x - (car_x + 60))
            break

    # --- Display Results ---
    if frames:
        gif_buffer = io.BytesIO()
        frames[0].save(gif_buffer, format="GIF", save_all=True, append_images=frames[1:], duration=50, loop=0)
        st.image(gif_buffer)
        
        # Plot Telemetry Data
        st.write("### Telemetry Data")
        
        # Invert the X position so it shows distance from wall (450 down to 0) left-to-right
        chart_data = pd.DataFrame({
            "Distance to Wall (px)": [float(wall_x - x) for x in positions],
            "Velocity (px/frame)": velocities,
            "Acceleration (px/frame²)": accelerations
        })
        
        melted = chart_data.melt("Distance to Wall (px)", var_name="Metric", value_name="Value")
        
        c = alt.Chart(melted).mark_line().encode(
            x=alt.X('Distance to Wall (px)', scale=alt.Scale(domain=[500, 0])),
            y='Value',
            color='Metric'
        )
        st.altair_chart(c, use_container_width=True)

    if status == "SAFE":
        frames_taken = len(frames)
        # Score calculation: we want to penalize large stop distance AND large frames
        # Base score 10000, max final_dist ~350, max frames ~100
        score = max(0, 10000 - (final_dist * 10) - (frames_taken * 20))
        
        st.success(f"✅ Stopped safely! Distance: {final_dist:.2f}m | Time: {frames_taken} frames | Score: {score:.0f}")
        # Save to Leaderboard
        with FileLock(LOCK_FILE):
            df = pd.read_csv(LEADERBOARD_FILE)
            new_row = pd.DataFrame([{
                "Student Name": name, 
                "Score": round(score, 0),
                "Stop Distance (m)": round(final_dist, 2), 
                "Time (frames)": frames_taken,
                "Status": "SAFE"
            }])
            pd.concat([df, new_row]).to_csv(LEADERBOARD_FILE, index=False)
        st.balloons()
    else:
        st.error("💥 CRASHED! Logic needs improvement.")

    # Cleanup temporary files
    if os.path.exists(temp_c): os.remove(temp_c)
    if os.path.exists(logic_bin): os.remove(logic_bin)

# --- Sidebar: Leaderboard ---
# Rendered at the end of the script to ensure it captures any newly saved scores from this run!
st.sidebar.header("🏆 Top AI Drivers")
with FileLock(LOCK_FILE):
    df_latest = pd.read_csv(LEADERBOARD_FILE)

# Only show successful stops, sorted by Score descending (Targeting closest distance and fastest time)
winners = df_latest[df_latest["Status"] == "SAFE"].sort_values(by="Score", ascending=False).head(10)
if len(winners) > 0:
    # Handle ties: users with the exact same score receive the exact same rank
    winners.insert(0, "Rank", winners["Score"].rank(method="min", ascending=False).astype(int))
    st.sidebar.dataframe(
        winners[["Rank", "Student Name", "Score", "Stop Distance (m)", "Time (frames)"]], 
        hide_index=True
    )
else:
    st.sidebar.info("No successful runs yet. Be the first!")