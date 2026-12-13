"""Open the development comparison, retaining the original profile arguments."""

import sys

if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1] == "development":
        from development.__main__ import main

        main(sys.argv[2:])
    else:
        from choices.__main__ import main

        main()
