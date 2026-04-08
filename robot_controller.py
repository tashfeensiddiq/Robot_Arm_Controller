import asyncio
import random


# --- 1. SHARED STATE & MUTEX ---
class RobotState:
    """
    Represents the physical state of the 6-DOF robotic arm.
    Uses a Mutex to protect shared joint data.
    """

    def __init__(self):
        # 6-DOF Joint positions initialized to 0.0 degrees [cite: 6]
        self.joint_positions = [0.0] * 6
        # Mutex to protect the shared joint state
        self.lock = asyncio.Lock()

    # --- 2. RTOS TASKS ---


async def safety_monitor(stop_event):
    """
    Safety monitoring task.
    Simulates an emergency stop condition after a short delay.
    """
    await asyncio.sleep(5)  # Let the simulation run for 5 seconds
    print("\n[SAFETY] !!! EMERGENCY STOP TRIGGERED !!!")
    stop_event.set()  # Trigger the event flag to halt motion [cite: 12, 21]


async def trajectory_planner(command_queue, stop_event):
    """
    Trajectory planning task.
    Generates target positions and sends them via a Queue.
    """
    while not stop_event.is_set():
        # Generate target coordinates for the 6 joints (-90 to 90 degrees)
        targets = [round(random.uniform(-90, 90), 2) for _ in range(6)]
        print(f"[PLANNER] New Trajectory Target Sent to Queue: {targets}")

        # Pass trajectory commands to the servo tasks [cite: 18]
        await command_queue.put(targets)
        await asyncio.sleep(10)  # Plan a new movement every 2 seconds


async def servo_controller(joint_id, state, command_queue, stop_event):
    """
    Hard Real-Time Task for joint control.
    Demonstrates deadline satisfaction and priority inversion avoidance.
    """
    while not stop_event.is_set():
        start_time = asyncio.get_event_loop().time()

        if not command_queue.empty():
            # Retrieve latest commands from the queue [cite: 10, 18]
            targets = await command_queue.get()
            target_pos = targets[joint_id]

            # LO3: Mutex protection for shared joint data
            async with state.lock:
                # LO5: Simulate servo driver behavior [cite: 13, 28]
                # Numerical model: move 10% toward target per tick
                current = state.joint_positions[joint_id]
                diff = target_pos - current
                state.joint_positions[joint_id] += diff * 0.1

                print(f"[SERVO {joint_id}] Position Updated: {state.joint_positions[joint_id]:.2f}°")

        # LO1: Maintain fixed real-time intervals (100ms) [cite: 10, 14, 26]
        end_time = asyncio.get_event_loop().time()
        sleep_time = max(0, 0.1 - (end_time - start_time))
        await asyncio.sleep(sleep_time)


# --- 3. MAIN KERNEL / EXECUTION ---

async def main():
    print("--- Starting Industrial Robot Arm Controller Simulation ---")
    print("Implementation: 6-DOF Simulation in Python")

    # Initialize RTOS Services [cite: 15]
    state = RobotState()
    command_queue = asyncio.Queue(maxsize=1)  # Queues for communication [cite: 18]
    stop_event = asyncio.Event()  # Event flags for safety [cite: 20]

    # Create the task list
    tasks = [
        trajectory_planner(command_queue, stop_event),
        safety_monitor(stop_event)
    ]

    # Instantiate 6 individual servo driver tasks [cite: 16, 28]
    for i in range(6):
        tasks.append(servo_controller(i, state, command_queue, stop_event))

    # Run all tasks concurrently to simulate an RTOS environment
    await asyncio.gather(*tasks)

    print("\n--- Simulation Halted Safely ---")
    return state  # Handing the state back to the caller


if __name__ == "__main__":
    # Initialize the simulation and capture the final state
    final_state = None
    try:
        final_state = asyncio.run(main())
    except KeyboardInterrupt:
        print("\nSimulation interrupted by user.")

    # Verification of final positions
    if final_state:
        formatted_positions = [f"{p:.2f}°" for p in final_state.joint_positions]
        print(f"Final Joint Positions at Halt: {formatted_positions}")