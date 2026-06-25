import statistics

class BenchmarkRecorder:
    """Records raw observations from benchmark execution.
    
    Stores events without any calculations or aggregations.
    Metrics are computed only after the benchmark completes.
    """
    
    def __init__(self) -> None:
        """Initialize the recorder."""
        self.response_times: list[int] = []  # nanoseconds
        self.staleness_values: list[int] = []  # nanoseconds
        self.persist_count: int = 0
        self.write_count: int = 0
        self._persist_events: list[tuple[str, int, int]] = []  # (key, write_ts, persist_ts)
    
    def record_response_time(self, latency_ns: int) -> None:
        """Record the response time experienced by the caller."""
        self.response_times.append(latency_ns)
    
    def record_write(self) -> None:
        """Record that a write operation was issued."""
        self.write_count += 1
    
    def on_persist(self, key: str, write_timestamp_ns: int, persist_timestamp_ns: int) -> None:
        """Callback when persistence occurs.
        
        Called by the cache strategy when a write is actually persisted to the backend.
        
        Args:
            key: The key that was persisted.
            write_timestamp_ns: Timestamp when the write was issued (nanoseconds).
            persist_timestamp_ns: Timestamp when persistence completed (nanoseconds).
        """
        self.persist_count += 1
        staleness = persist_timestamp_ns - write_timestamp_ns
        self.staleness_values.append(staleness)
        self._persist_events.append((key, write_timestamp_ns, persist_timestamp_ns))


class BenchmarkReport:
    """Computes and formats benchmark metrics from recorded observations."""
    
    def __init__(self, recorder: BenchmarkRecorder) -> None:
        """Initialize report with recorded data.
        
        Args:
            recorder: BenchmarkRecorder instance with collected observations.
        """
        self.recorder = recorder
    
    def get_response_time_p50(self) -> float:
        """Get 50th percentile (median) of write latencies in microseconds."""
        if not self.recorder.response_times:
            return 0.0
        return statistics.median(self.recorder.response_times) / 1000
    
    def get_response_time_p95(self) -> float:
        """Get 95th percentile of write latencies in microseconds."""
        if not self.recorder.response_times:
            return 0.0
        sorted_latencies = sorted(self.recorder.response_times)
        index = int(len(sorted_latencies) * 0.95)
        return sorted_latencies[index] / 1000
    
    def get_response_time_p99(self) -> float:
        """Get 99th percentile of write latencies in microseconds."""
        if not self.recorder.response_times:
            return 0.0
        sorted_latencies = sorted(self.recorder.response_times)
        index = int(len(sorted_latencies) * 0.99)
        return sorted_latencies[index] / 1000

    def get_staleness_p50(self) -> float:
            """Get 50th percentile (median) of staleness in microseconds."""
            if not self.recorder.staleness_values:
                return 0.0
            return statistics.median(self.recorder.staleness_values) / 1000
    
    def get_staleness_average(self) -> float:
        """Get average staleness in microseconds."""
        if not self.recorder.staleness_values:
            return 0.0
        return statistics.mean(self.recorder.staleness_values) / 1000
    
    def get_staleness_p95(self) -> float:
        """Get 95th percentile of staleness in microseconds."""
        if not self.recorder.staleness_values:
            return 0.0
        sorted_staleness = sorted(self.recorder.staleness_values)
        index = int(len(sorted_staleness) * 0.95)
        return sorted_staleness[index] / 1000
    
    def get_staleness_max(self) -> float:
        """Get maximum staleness in microseconds."""
        if not self.recorder.staleness_values:
            return 0.0
        return max(self.recorder.staleness_values) / 1000
    
    def get_write_amplification(self) -> float:
        """Get write amplification ratio (persist_count / write_count)."""
        if self.recorder.write_count == 0:
            return 0.0
        return self.recorder.persist_count / self.recorder.write_count
    
    def print_report(self, strategy_name: str = "Unknown Strategy") -> None:
        """Print a formatted benchmark report.
        
        Args:
            strategy_name: Name of the strategy being benchmarked.
        """
        print(f"\n{'='*60}")
        print(f"Strategy: {strategy_name}")
        print(f"{'='*60}\n")
        
        # Response Time section
        print("Response Time (μs)")
        print(f"  p50: {self.get_response_time_p50():.2f}")
        print(f"  p95: {self.get_response_time_p95():.2f}")
        print(f"  p99: {self.get_response_time_p99():.2f}")
        
        # Staleness section
        print("\nStaleness (μs)")
        print(f"  avg: {self.get_staleness_average():.2f}")
        print(f"  p95: {self.get_staleness_p95():.2f}")
        print(f"  max: {self.get_staleness_max():.2f}")
        
        # Write Amplification section
        print(f"\nWrite Amplification")
        print(f"  {self.get_write_amplification():.2f}")
        
        # Summary statistics
        print(f"\nSummary")
        print(f"  Total writes: {self.recorder.write_count}")
        print(f"  Total persists: {self.recorder.persist_count}")
        print(f"  Unique keys with persistence: {len(set(k for k, _, _ in self.recorder._persist_events))}")
        print(f"\n{'='*60}\n")
