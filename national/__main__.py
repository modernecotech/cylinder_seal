"""National choices, with compatibility for earlier command lines."""

import sys

if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["archive"]:
        from releases import replay
        replay(args[1:])
    elif args[:1] == ["development"]:
        from development.__main__ import main

        main(args[1:])
    elif any(
        arg.split("=")[0]
        in {"--profile", "--drivers", "--paths", "--changes", "--condition", "--mix"}
        for arg in args
    ):
        from choices.__main__ import main

        main()
    else:
        from iraq.__main__ import main

        main(args)
