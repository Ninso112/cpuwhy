"""
Core implementation for cpuwhy.

This module provides classes for reading CPU and process statistics
from /proc filesystem and analyzing system load.
"""

import os
import time
import json
from collections import defaultdict
from typing import Dict, List, Tuple, Optional


class CPUStats:
    """Read and calculate CPU utilization from /proc/stat."""

    def __init__(self):
        # Get clock ticks per second (usually 100)
        try:
            if hasattr(os, 'sysconf_names') and hasattr(os, 'sysconf'):
                if 'SC_CLK_TCK' in os.sysconf_names:
                    self.clock_ticks = os.sysconf(os.sysconf_names['SC_CLK_TCK'])
                else:
                    self.clock_ticks = 100  # Default fallback
            else:
                self.clock_ticks = 100  # Default fallback
        except (AttributeError, OSError, ValueError, KeyError):
            self.clock_ticks = 100  # Default fallback
        if self.clock_ticks <= 0:
            self.clock_ticks = 100  # Default fallback

    def read_cpu_stat(self) -> Dict[str, float]:
        """
        Read CPU statistics from /proc/stat.

        Returns:
            Dictionary with CPU time values in jiffies (user, nice, system,
            idle, iowait, irq, softirq, steal, guest, guest_nice)
        """
        with open('/proc/stat', 'r') as f:
            line = f.readline()
            # Read the aggregate "cpu" line (first line)
            parts = line.split()
            if parts[0] != 'cpu':
                raise ValueError("Expected 'cpu' as first token in /proc/stat")

        # Parse CPU stats: cpu user nice system idle iowait irq softirq steal guest guest_nice
        # Field indices: 0=cpu, 1=user, 2=nice, 3=system, 4=idle, 5=iowait, 6=irq, 7=softirq
        # 8=steal (optional), 9=guest (optional), 10=guest_nice (optional)
        stats = {
            'user': float(parts[1]),
            'nice': float(parts[2]) if len(parts) > 2 else 0.0,
            'system': float(parts[3]) if len(parts) > 3 else 0.0,
            'idle': float(parts[4]) if len(parts) > 4 else 0.0,
            'iowait': float(parts[5]) if len(parts) > 5 else 0.0,
            'irq': float(parts[6]) if len(parts) > 6 else 0.0,
            'softirq': float(parts[7]) if len(parts) > 7 else 0.0,
            'steal': float(parts[8]) if len(parts) > 8 else 0.0,
            'guest': float(parts[9]) if len(parts) > 9 else 0.0,
            'guest_nice': float(parts[10]) if len(parts) > 10 else 0.0,
            'timestamp': time.time()
        }

        return stats

    def calculate_utilization(self, start: Dict[str, float], end: Dict[str, float]) -> Dict[str, float]:
        """
        Calculate CPU utilization percentages from two samples.

        Args:
            start: First CPU stats sample
            end: Second CPU stats sample

        Returns:
            Dictionary with CPU utilization percentages
        """
        # Calculate deltas
        delta_user = end['user'] - start['user']
        delta_nice = end['nice'] - start['nice']
        delta_system = end['system'] - start['system']
        delta_idle = end['idle'] - start['idle']
        delta_iowait = end['iowait'] - start['iowait']
        delta_irq = end['irq'] - start['irq']
        delta_softirq = end['softirq'] - start['softirq']
        delta_steal = end['steal'] - start['steal']

        # Guest time is already included in user/nice, so we subtract it
        delta_guest = end['guest'] - start['guest']
        delta_guest_nice = end['guest_nice'] - start['guest_nice']

        # Guest time is already included in user/nice, so we subtract it for display
        # But it's still part of active CPU time, so we don't subtract it from total
        delta_user_real = delta_user - delta_guest
        delta_nice_real = delta_nice - delta_guest_nice

        # Total active time (includes guest time, which is already in user/nice)
        delta_active = delta_user + delta_nice + delta_system + delta_irq + delta_softirq + delta_steal

        # Total CPU time (idle + active + iowait)
        delta_total = delta_idle + delta_active + delta_iowait

        if delta_total == 0:
            # No time passed or system was suspended
            return {
                'user': 0.0,
                'nice': 0.0,
                'system': 0.0,
                'idle': 0.0,
                'iowait': 0.0,
                'irq': 0.0,
                'softirq': 0.0,
                'steal': 0.0,
                'total': 0.0
            }

        # Calculate percentages
        utilization = {
            'user': (delta_user_real / delta_total) * 100.0,
            'nice': (delta_nice_real / delta_total) * 100.0,
            'system': (delta_system / delta_total) * 100.0,
            'idle': (delta_idle / delta_total) * 100.0,
            'iowait': (delta_iowait / delta_total) * 100.0,
            'irq': (delta_irq / delta_total) * 100.0,
            'softirq': (delta_softirq / delta_total) * 100.0,
            'steal': (delta_steal / delta_total) * 100.0,
            'total': (delta_active / delta_total) * 100.0
        }

        return utilization


class ProcessStats:
    """Read and calculate process CPU usage from /proc/[pid]/stat."""

    def __init__(self):
        # Get clock ticks per second (usually 100)
        try:
            if hasattr(os, 'sysconf_names') and hasattr(os, 'sysconf'):
                if 'SC_CLK_TCK' in os.sysconf_names:
                    self.clock_ticks = os.sysconf(os.sysconf_names['SC_CLK_TCK'])
                else:
                    self.clock_ticks = 100  # Default fallback
            else:
                self.clock_ticks = 100  # Default fallback
        except (AttributeError, OSError, ValueError, KeyError):
            self.clock_ticks = 100  # Default fallback
        if self.clock_ticks <= 0:
            self.clock_ticks = 100  # Default fallback
        self.cpu_count = os.cpu_count() or 1
        self.process_names = {}  # Cache for process names

    def get_all_pids(self) -> List[int]:
        """
        Get list of all process IDs from /proc.

        Returns:
            List of process IDs as integers
        """
        pids = []
        try:
            for entry in os.listdir('/proc'):
                if entry.isdigit():
                    pids.append(int(entry))
        except (OSError, PermissionError):
            pass
        return pids

    def get_process_name(self, pid: int) -> str:
        """
        Get process name from /proc/[pid]/comm or /proc/[pid]/cmdline.

        Args:
            pid: Process ID

        Returns:
            Process name, or empty string if not readable
        """
        if pid in self.process_names:
            return self.process_names[pid]

        name = ""
        # Try /proc/[pid]/comm first (simpler, just the command name)
        try:
            with open(f'/proc/{pid}/comm', 'r') as f:
                name = f.read().strip()
        except (IOError, OSError):
            # Fall back to cmdline
            try:
                with open(f'/proc/{pid}/cmdline', 'r') as f:
                    cmdline = f.read().strip('\x00')
                    if cmdline:
                        name = cmdline.split('\x00')[0].split('/')[-1]
                    else:
                        name = f"pid_{pid}"
            except (IOError, OSError):
                name = f"pid_{pid}"

        self.process_names[pid] = name
        return name

    def read_process_stat(self, pid: int) -> Optional[Dict[str, float]]:
        """
        Read process statistics from /proc/[pid]/stat.

        Args:
            pid: Process ID

        Returns:
            Dictionary with process stats, or None if process doesn't exist
        """
        try:
            with open(f'/proc/{pid}/stat', 'r') as f:
                line = f.read()
        except (IOError, OSError, FileNotFoundError):
            return None

        # Parse /proc/[pid]/stat
        # Fields: pid, comm, state, ppid, pgrp, session, tty_nr, tty_pgrp,
        # flags, min_flt, cmin_flt, maj_flt, cmaj_flt, utime, stime, ...
        # Note: comm field can contain spaces and parentheses, so we need special handling
        parts = line.split()

        if len(parts) < 15:
            return None

        # Find the closing parenthesis for comm field
        # comm is field 1 and can be "(process name)" or just "name"
        # We need to find where the actual fields start
        comm_end = line.find(')')
        if comm_end == -1:
            return None

        # Extract fields after comm
        rest = line[comm_end + 1:].split()
        if len(rest) < 13:
            return None

        try:
            utime = float(rest[11])  # utime is field 14 (index 11 after comm)
            stime = float(rest[12])  # stime is field 15 (index 12 after comm)
        except (ValueError, IndexError):
            return None

        return {
            'pid': pid,
            'utime': utime,
            'stime': stime,
            'timestamp': time.time()
        }

    def calculate_process_cpu(self, start: Dict[str, float], end: Dict[str, float], 
                            wall_time: float) -> float:
        """
        Calculate CPU percentage for a process between two samples.

        Args:
            start: First process stats sample
            end: Second process stats sample
            wall_time: Wall clock time difference in seconds

        Returns:
            CPU usage percentage
        """
        if wall_time == 0:
            return 0.0

        # Calculate CPU time delta (in jiffies)
        delta_utime = end['utime'] - start['utime']
        delta_stime = end['stime'] - start['stime']
        delta_cpu = delta_utime + delta_stime

        # Convert jiffies to seconds
        cpu_time_seconds = delta_cpu / self.clock_ticks

        # Calculate percentage: (CPU time / wall time) * 100
        # Multiply by CPU count because CPU percentage is per-core
        cpu_percent = (cpu_time_seconds / wall_time) * 100.0 * self.cpu_count

        return cpu_percent


class LoadAverage:
    """Read and interpret system load average from /proc/loadavg."""

    def __init__(self):
        self.cpu_count = os.cpu_count() or 1

    def read_loadavg(self) -> Dict[str, float]:
        """
        Read load average from /proc/loadavg.

        Returns:
            Dictionary with 1min, 5min, 15min load averages
        """
        try:
            with open('/proc/loadavg', 'r') as f:
                line = f.read().strip()
                parts = line.split()
        except (IOError, OSError):
            return {'1min': 0.0, '5min': 0.0, '15min': 0.0}

        loadavg = {
            '1min': float(parts[0]),
            '5min': float(parts[1]),
            '15min': float(parts[2]),
            'cpu_count': self.cpu_count
        }

        return loadavg

    def interpret_load(self, loadavg: Dict[str, float]) -> str:
        """
        Interpret load average values.

        Args:
            loadavg: Dictionary with load average values

        Returns:
            Interpretation string
        """
        cpu_count = loadavg.get('cpu_count', 1)
        load_1min = loadavg['1min']

        if load_1min < cpu_count * 0.7:
            return "normal"
        elif load_1min < cpu_count * 2.0:
            return "moderate"
        else:
            return "high"


class Sampler:
    """Sample CPU and process statistics over a time window."""

    def __init__(self):
        self.cpu_stats = CPUStats()
        self.process_stats = ProcessStats()
        self.loadavg = LoadAverage()
        self.snapshots = []

    def collect_snapshot(self) -> Optional[Dict]:
        """
        Collect one snapshot of CPU and process statistics.

        Returns:
            Dictionary with snapshot data, or None on error
        """
        snapshot = {
            'timestamp': time.time(),
            'cpu': None,
            'processes': {},
            'loadavg': None
        }

        try:
            snapshot['cpu'] = self.cpu_stats.read_cpu_stat()
            snapshot['loadavg'] = self.loadavg.read_loadavg()

            # Sample all processes
            pids = self.process_stats.get_all_pids()
            for pid in pids:
                proc_stat = self.process_stats.read_process_stat(pid)
                if proc_stat:
                    snapshot['processes'][pid] = proc_stat

        except (IOError, OSError, ValueError) as e:
            return None

        return snapshot

    def sample(self, duration: float, interval: float) -> List[Dict]:
        """
        Sample system statistics over a time window.

        Args:
            duration: Total sampling duration in seconds
            interval: Time between samples in seconds

        Returns:
            List of snapshot dictionaries
        """
        self.snapshots = []
        start_time = time.time()
        end_time = start_time + duration

        while time.time() < end_time:
            snapshot = self.collect_snapshot()
            if snapshot:
                self.snapshots.append(snapshot)

            # Sleep until next interval, but don't sleep past end_time
            sleep_time = min(interval, end_time - time.time())
            if sleep_time > 0:
                time.sleep(sleep_time)

        # Collect one final snapshot
        snapshot = self.collect_snapshot()
        if snapshot:
            self.snapshots.append(snapshot)

        return self.snapshots

    def aggregate_results(self) -> Dict:
        """
        Aggregate sampling results into final statistics.

        Returns:
            Dictionary with aggregated CPU stats, top processes, and load average
        """
        if len(self.snapshots) < 2:
            # Need at least 2 snapshots to calculate deltas
            return {
                'cpu': {},
                'processes': [],
                'loadavg': {},
                'error': 'Insufficient samples'
            }

        # Calculate CPU utilization from first and last snapshot
        first_cpu = self.snapshots[0]['cpu']
        last_cpu = self.snapshots[-1]['cpu']
        cpu_util = self.cpu_stats.calculate_utilization(first_cpu, last_cpu)

        # Aggregate process CPU usage
        # Track process stats across all snapshots
        process_deltas = defaultdict(lambda: {'start': None, 'end': None, 'name': ''})

        for snapshot in self.snapshots:
            timestamp = snapshot['timestamp']
            for pid, proc_stat in snapshot['processes'].items():
                if process_deltas[pid]['start'] is None:
                    process_deltas[pid]['start'] = proc_stat
                    process_deltas[pid]['name'] = self.process_stats.get_process_name(pid)
                process_deltas[pid]['end'] = proc_stat

        # Calculate CPU percentages for all processes
        wall_time = self.snapshots[-1]['timestamp'] - self.snapshots[0]['timestamp']
        process_cpu_list = []

        for pid, data in process_deltas.items():
            if data['start'] and data['end']:
                cpu_percent = self.process_stats.calculate_process_cpu(
                    data['start'], data['end'], wall_time
                )
                process_cpu_list.append({
                    'pid': pid,
                    'name': data['name'],
                    'cpu_percent': cpu_percent
                })

        # Sort by CPU percentage
        process_cpu_list.sort(key=lambda x: x['cpu_percent'], reverse=True)

        # Get latest load average
        latest_loadavg = self.loadavg.read_loadavg()

        return {
            'cpu': cpu_util,
            'processes': process_cpu_list,
            'loadavg': latest_loadavg,
            'sampling_duration': wall_time
        }


class Analyzer:
    """Analyze CPU statistics and generate diagnostic summaries."""

    def __init__(self):
        self.cpu_count = os.cpu_count() or 1

    def analyze_cpu(self, cpu_stats: Dict[str, float]) -> str:
        """
        Analyze CPU utilization and generate diagnosis.

        Args:
            cpu_stats: CPU utilization percentages

        Returns:
            Diagnostic string
        """
        if not cpu_stats:
            return "Unable to analyze CPU usage"

        total = cpu_stats.get('total', 0.0)
        iowait = cpu_stats.get('iowait', 0.0)
        user = cpu_stats.get('user', 0.0)
        system = cpu_stats.get('system', 0.0)

        if total < 20.0:
            return "System appears mostly idle"
        elif iowait > 30.0:
            return "High I/O wait suggests I/O bottleneck"
        elif iowait > 15.0:
            return "Moderate I/O wait detected"
        elif total > 80.0:
            if (user + system) > (total * 0.8):
                return "System appears CPU-bound (high user+system time)"
            else:
                return "System appears CPU-bound"
        else:
            return "System under moderate CPU load"

    def analyze_load(self, loadavg: Dict[str, float]) -> str:
        """
        Analyze load average and generate interpretation.

        Args:
            loadavg: Load average dictionary

        Returns:
            Interpretation string
        """
        load_1min = loadavg.get('1min', 0.0)
        cpu_count = loadavg.get('cpu_count', self.cpu_count)

        if load_1min < cpu_count * 0.7:
            return f"Load average is normal ({load_1min:.2f} < {cpu_count} cores)"
        elif load_1min < cpu_count * 2.0:
            return f"Load average is moderate ({load_1min:.2f} for {cpu_count} cores)"
        else:
            return f"Load average is high ({load_1min:.2f} for {cpu_count} cores) - system may be overloaded"


class Formatter:
    """Format output for human-readable display or JSON."""

    def __init__(self):
        self.colors_enabled = True

    def colorize(self, text: str, color: str) -> str:
        """
        Apply ANSI color codes to text.

        Args:
            text: Text to colorize
            color: Color name (red, green, yellow, blue, cyan, magenta)

        Returns:
            Colorized text if colors enabled, otherwise original text
        """
        if not self.colors_enabled:
            return text

        colors = {
            'red': '\033[91m',
            'green': '\033[92m',
            'yellow': '\033[93m',
            'blue': '\033[94m',
            'cyan': '\033[96m',
            'magenta': '\033[95m',
            'reset': '\033[0m'
        }

        code = colors.get(color, '')
        reset = colors.get('reset', '')
        return f"{code}{text}{reset}"

    def format_text(self, results: Dict, top_n: int = 5) -> str:
        """
        Format results as human-readable text.

        Args:
            results: Aggregated results dictionary
            top_n: Number of top processes to show

        Returns:
            Formatted text string
        """
        output = []
        output.append(self.colorize("CPU Usage Analysis", 'cyan'))
        output.append("=" * 50)

        # CPU utilization
        cpu_stats = results.get('cpu', {})
        if cpu_stats:
            output.append("\nCPU Utilization:")
            output.append(f"  User:   {cpu_stats.get('user', 0.0):6.2f}%")
            output.append(f"  System: {cpu_stats.get('system', 0.0):6.2f}%")
            output.append(f"  Idle:   {cpu_stats.get('idle', 0.0):6.2f}%")
            output.append(f"  I/O Wait: {cpu_stats.get('iowait', 0.0):6.2f}%")
            output.append(f"  Total:  {cpu_stats.get('total', 0.0):6.2f}%")
        else:
            output.append("\nCPU Utilization: Unable to calculate")

        # Load average
        loadavg = results.get('loadavg', {})
        if loadavg:
            output.append(f"\nLoad Average:")
            output.append(f"  1min: {loadavg.get('1min', 0.0):.2f}")
            output.append(f"  5min: {loadavg.get('5min', 0.0):.2f}")
            output.append(f"  15min: {loadavg.get('15min', 0.0):.2f}")

        # Top processes
        processes = results.get('processes', [])
        if processes:
            output.append(f"\nTop {top_n} Processes by CPU Usage:")
            for i, proc in enumerate(processes[:top_n], 1):
                name = proc.get('name', 'unknown')
                cpu = proc.get('cpu_percent', 0.0)
                pid = proc.get('pid', 0)
                output.append(f"  {i}. {name[:40]:<40} PID: {pid:>6}  CPU: {cpu:6.2f}%")

        # Diagnosis
        analyzer = Analyzer()
        cpu_diagnosis = analyzer.analyze_cpu(cpu_stats)
        load_diagnosis = analyzer.analyze_load(loadavg) if loadavg else ""

        output.append(f"\n{self.colorize('Diagnosis:', 'yellow')}")
        output.append(f"  {cpu_diagnosis}")
        if load_diagnosis:
            output.append(f"  {load_diagnosis}")

        output.append("")
        return "\n".join(output)

    def format_json(self, results: Dict) -> str:
        """
        Format results as JSON.

        Args:
            results: Aggregated results dictionary

        Returns:
            JSON string
        """
        # Create JSON-serializable structure
        json_data = {
            'cpu': results.get('cpu', {}),
            'loadavg': results.get('loadavg', {}),
            'top_processes': [
                {
                    'pid': p.get('pid'),
                    'name': p.get('name'),
                    'cpu_percent': p.get('cpu_percent')
                }
                for p in results.get('processes', [])
            ],
            'sampling_duration': results.get('sampling_duration', 0.0)
        }

        # Add diagnosis
        analyzer = Analyzer()
        cpu_stats = results.get('cpu', {})
        loadavg = results.get('loadavg', {})
        json_data['diagnosis'] = {
            'cpu': analyzer.analyze_cpu(cpu_stats),
            'load': analyzer.analyze_load(loadavg) if loadavg else ""
        }

        return json.dumps(json_data, indent=2)
