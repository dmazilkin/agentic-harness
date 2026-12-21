from agentic_harness.harness import agent_loop
from agentic_harness.telemetry import setup_telemetry, shutdown_telemetry


def main():
    setup_telemetry()
    try:
        agent_loop()
    finally:
        shutdown_telemetry()


if __name__ == '__main__':
    main()