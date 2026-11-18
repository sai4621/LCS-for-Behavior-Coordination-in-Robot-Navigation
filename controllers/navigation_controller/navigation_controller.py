import math
from controller import Robot


robot = Robot()

timestep = int(robot.getBasicTimeStep())

lidar = robot.getDevice("LDS-01")
lidar.enable(timestep)
next_print = robot.getTime() + 0.5
    

left_motor = robot.getDevice("left wheel motor")
right_motor = robot.getDevice("right wheel motor")

left_motor.setPosition(float("inf"))
right_motor.setPosition(float("inf"))

left_motor.setVelocity(0.0)
right_motor.setVelocity(0.0)


while robot.step(timestep) != -1:

    ranges = lidar.getRangeImage()
    count = len(ranges)
    sector_size = count // 12


    front_start = 5 * sector_size
    front_end = 7 * sector_size

    front_ranges = [
        d for d in ranges[front_start:front_end]
        if math.isfinite(d)
        and lidar.getMinRange() <= d < lidar.getMaxRange()
    ]

    front_distance = (
        min(front_ranges) if front_ranges else float("inf")
    )

    safety_distance = 0.35

    if front_distance < safety_distance:
        left_motor.setVelocity(1.0)
        right_motor.setVelocity(-1.0)
        action = "TURNING"
    else:
        left_motor.setVelocity(2.0)
        right_motor.setVelocity(2.0)
        action = "MOVING FORWARD"

    if robot.getTime() >= next_print:
        all_valid = [
            d for d in ranges
            if math.isfinite(d)
            and lidar.getMinRange() <= d < lidar.getMaxRange()
        ]
    
        nearest_anywhere = min(all_valid) if all_valid else float("inf")
    
        print(
            f"Front: {front_distance:.2f} m | "
            f"Anywhere: {nearest_anywhere:.2f} m | "
            f"Action: {action}",
            flush=True
        )
    
        next_print = robot.getTime() + 0.5
