#include <stdio.h>

int main() {
    float distance;
    // Python will "type" the distance into this C program
    if (scanf("%f", &distance) == 1) {
        // Simple Student Logic
        if (distance < 150.0) {
            printf("BRAKE\n");
        } else {
            printf("GO\n");
        }
    }
    return 0;
}