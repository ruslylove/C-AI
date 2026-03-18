#include <stdio.h>

int main() {
    float distance;
    int state;
    
    // Read both distance and the secondary state variable sent by Python
    if (scanf("%f", &distance) == 1 && scanf("%d", &state) == 1) {
        
        // === IF-ELSE LADDER APPROACH ===
        // This structure allows the AI to organize distance thresholds into zones.
        
        if (distance <= 40.0) {
            // CRITICAL STOP ZONE 
            // Final hard brake to ensure full stop
            printf("BRAKE\n");
        } 
        else if (distance <= 60.0) {
            // PUMP BRAKE: COAST/ACCELERATE ZONE
            // We released the brake to inch closer to the wall!
            printf("GO\n");
        } 
        else if (distance <= 85.0) {
            // TAP BRAKE ZONE
            // Slow down early to shed velocity safely, but don't commit to full stop yet
            printf("BRAKE\n");
        }
        else {
            // START/SAFE ZONE
            // Full speed ahead
            printf("GO\n");
        }
    }
    
    return 0;
}
