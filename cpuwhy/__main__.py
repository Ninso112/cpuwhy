#!/usr/bin/env python3
"""
Entry point for cpuwhy CLI tool.

This module provides the command-line interface for cpuwhy.
"""

import sys
import argparse
from cpuwhy.cpuwhy import Sampler, Formatter


def main():
    """Main entry point for cpuwhy CLI."""
    parser = argparse.ArgumentParser(
        description='Sample CPU usage over a time window and provide diagnostic analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  cpuwhy                    # Sample for 5 seconds (default)
  cpuwhy --duration 10      # Sample for 10 seconds
  cpuwhy --top 10           # Show top 10 processes
  cpuwhy --json             # Output as JSON
  cpuwhy --no-color         # Disable colored output
        """
    )

    parser.add_argument(
        '--duration',
        type=float,
        default=5.0,
        metavar='SECONDS',
        help='Sampling window duration in seconds (default: 5.0)'
    )

    parser.add_argument(
        '--top',
        type=int,
        default=5,
        metavar='N',
        help='Number of top processes to show (default: 5)'
    )

    parser.add_argument(
        '--interval',
        type=float,
        default=0.5,
        metavar='SECONDS',
        help='Sampling interval in seconds (default: 0.5)'
    )

    parser.add_argument(
        '--json',
        action='store_true',
        help='Output results as JSON'
    )

    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Disable colored output'
    )

    args = parser.parse_args()

    # Validate arguments
    if args.duration <= 0:
        print("Error: duration must be positive", file=sys.stderr)
        sys.exit(1)

    if args.interval <= 0:
        print("Error: interval must be positive", file=sys.stderr)
        sys.exit(1)

    if args.interval > args.duration:
        print("Error: interval cannot be greater than duration", file=sys.stderr)
        sys.exit(1)

    if args.top < 1:
        print("Error: top must be at least 1", file=sys.stderr)
        sys.exit(1)

    # Check if running on Linux
    import platform
    if platform.system() != 'Linux':
        print("Error: cpuwhy requires Linux (uses /proc filesystem)", file=sys.stderr)
        sys.exit(1)

    # Check if /proc/stat exists
    import os
    if not os.path.exists('/proc/stat'):
        print("Error: /proc/stat not found. This tool requires Linux.", file=sys.stderr)
        sys.exit(1)

    try:
        # Initialize sampler and formatter
        sampler = Sampler()
        formatter = Formatter()
        formatter.colors_enabled = not args.no_color

        # Perform sampling
        if not args.json:
            print(f"Sampling CPU usage for {args.duration:.1f} seconds...", file=sys.stderr)

        sampler.sample(args.duration, args.interval)
        results = sampler.aggregate_results()

        # Check for errors
        if 'error' in results:
            print(f"Error: {results['error']}", file=sys.stderr)
            sys.exit(1)

        # Format and print output
        if args.json:
            output = formatter.format_json(results)
            print(output)
        else:
            output = formatter.format_text(results, top_n=args.top)
            print(output)

    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        sys.exit(130)
    except PermissionError as e:
        print(f"Error: Permission denied - {e}", file=sys.stderr)
        print("Tip: Some process statistics may require elevated permissions", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
