# cpuwhy

> [!IMPORTANT]
> **This project is archived and no longer maintained.** Its successor is [RustWhy](https://github.com/Ninso112/rustwhy), which combines this and other diagnostic tools in a single binary. Use `rustwhy cpu` instead of `cpuwhy`.

cpuwhy is a small Linux command-line tool that explains why your CPU is busy. It samples CPU usage over a short time window, highlights top processes and system load, and summarizes whether the system is mainly CPU-bound, I/O-bound, or idle.

Instead of showing just a moment-in-time snapshot (like `top` or `htop`), cpuwhy samples over a configurable time window (default 5 seconds) and provides a condensed diagnostic summary.

## Features

- **Time-based sampling**: Samples CPU and process statistics over a configurable window (default: 5 seconds)
- **CPU utilization breakdown**: Shows user, system, idle, and I/O wait percentages
- **Top processes**: Identifies processes consuming the most CPU over the sampling window
- **Load average analysis**: Displays and interprets system load averages
- **Diagnostic summaries**: Provides interpretations like "CPU-bound", "I/O-wait high", or "mostly idle"
- **JSON output**: Optional JSON format for scripting and automation
- **Linux-only**: Uses `/proc` filesystem for accurate, low-overhead statistics

## Requirements

- Python 3.6 or higher
- Linux operating system (uses `/proc` filesystem)
- No external dependencies (uses Python standard library only)

## Installation

Install cpuwhy locally using pip:

```bash
pip install .
```

Or install in development/editable mode:

```bash
pip install -e .
```

After installation, the `cpuwhy` command will be available in your PATH.

## Usage

### Basic Usage

Run cpuwhy with default settings (5-second sampling window):

```bash
cpuwhy
```

### Custom Sampling Duration

Sample for a longer period (e.g., 10 seconds):

```bash
cpuwhy --duration 10
```

### Show More Processes

Display the top 10 processes instead of the default 5:

```bash
cpuwhy --top 10
```

### Custom Sampling Interval

Adjust the interval between samples (default: 0.5 seconds):

```bash
cpuwhy --interval 0.25
```

### JSON Output

Output results as JSON for scripting:

```bash
cpuwhy --json
```

### Disable Colors

Disable colored output (useful for logging or when colors aren't supported):

```bash
cpuwhy --no-color
```

### Combined Options

Combine multiple options:

```bash
cpuwhy --duration 10 --top 10 --json
```

## Interpretation Guide

### CPU-Bound vs I/O-Bound

cpuwhy helps distinguish between different types of system load:

- **CPU-bound**: High user + system CPU time, low I/O wait. The system is busy computing.
- **I/O-bound**: High I/O wait percentage. The system is waiting for disk or network I/O.
- **Mostly idle**: Low overall CPU usage (< 20%). The system has plenty of CPU capacity.

### Load Average

Load average represents the average number of runnable processes over 1, 5, and 15 minutes.

- **Normal**: Load average < number of CPU cores × 0.7
- **Moderate**: Load average between 0.7× and 2× the number of CPU cores
- **High**: Load average > 2× the number of CPU cores (system may be overloaded)

Note: Load average includes processes waiting for I/O, so high load with high I/O wait suggests I/O bottlenecks.

### Sample Output

```
CPU Usage Analysis
==================================================

CPU Utilization:
  User:     45.32%
  System:   12.18%
  Idle:     38.21%
  I/O Wait:   4.29%
  Total:    57.50%

Load Average:
  1min: 2.45
  5min: 2.12
  15min: 1.89

Top 5 Processes by CPU Usage:
  1. python3                                    PID:  12345  CPU:  25.32%
  2. chrome                                     PID:  23456  CPU:  18.45%
  3. code                                       PID:  34567  CPU:   8.12%
  4. gnome-shell                                PID:   1234  CPU:   3.45%
  5. firefox                                    PID:  45678  CPU:   2.18%

Diagnosis:
  System appears CPU-bound (high user+system time)
  Load average is moderate (2.45 for 4 cores)
```

## Command-Line Options

```
usage: cpuwhy [-h] [--duration SECONDS] [--top N] [--interval SECONDS]
              [--json] [--no-color]

Sample CPU usage over a time window and provide diagnostic analysis

optional arguments:
  -h, --help            show this help message and exit
  --duration SECONDS    Sampling window duration in seconds (default: 5.0)
  --top N               Number of top processes to show (default: 5)
  --interval SECONDS    Sampling interval in seconds (default: 0.5)
  --json                Output results as JSON
  --no-color            Disable colored output
```

## Limitations

1. **Linux-only**: This tool requires Linux and uses the `/proc` filesystem. It will not work on macOS, Windows, or other Unix-like systems.

2. **Short sampling windows**: Very short-lived CPU spikes may be missed if they occur between sampling intervals. The default 5-second window provides a good balance between accuracy and responsiveness.

3. **Process visibility**: Some processes may not be visible if you don't have permission to read `/proc/[pid]/stat`. The tool will continue to function but may miss some processes.

4. **Process name caching**: Process names are cached during sampling. If a process changes its name during the sampling window, the cached name will be used.

5. **Multi-core systems**: CPU percentages for processes are calculated per-core (multiplied by CPU count). A process can exceed 100% on a multi-core system.

## How It Works

cpuwhy reads system statistics from the Linux `/proc` filesystem:

- `/proc/stat`: Overall CPU statistics (user, system, idle, iowait, etc.)
- `/proc/[pid]/stat`: Per-process CPU time statistics
- `/proc/[pid]/comm` or `/proc/[pid]/cmdline`: Process names
- `/proc/loadavg`: System load averages

It takes multiple samples over the specified time window, calculates deltas between samples, and aggregates the results to provide accurate CPU usage percentages.

## License

This project is licensed under the GNU General Public License v3 (GPLv3). See the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## Author

cpuwhy is developed as an open-source tool for Linux system administrators and developers.
