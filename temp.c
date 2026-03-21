#include <stdio.h>

int main() {
    float distance;
    int state;
    
    // Read the distance to the wall and a dummy state variable sent by the Python simulation
    if (scanf("%f", &distance) == 1 && scanf("%d", &state) == 1) {
        
        // =========================================================
        // YOUR LOGIC GOES HERE (SIMPLE SCENARIO SKELETON)
        // =========================================================
        // Hint: The car travels at a max velocity of 15.0 px/frame.
        // The braking deceleration is -2.0 px/frame^2.
        // You must command the car to either "GO" or "BRAKE".
        // Use the kinematic formula vf^2 = vi^2 + 2ad to find the safest 
        // distance to initiate braking!
        
        if (distance <= 60.0 /* REPLACE WITH YOUR THRESHOLD */) {
            // Apply brakes
            printf("BRAKE\n");
        } else {
            // Keep going at max speed
            printf("GO\n");
        }
        
    }
    
    return 0;
}
