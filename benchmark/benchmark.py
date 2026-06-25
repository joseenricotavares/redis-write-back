import argparse
from time import perf_counter_ns
from typing import Any
from benchmark.dataset import generate_write_operations
from benchmark.metrics import BenchmarkRecorder, BenchmarkReport
from benchmark.targets import setup_target
from src.cache import CacheStrategyFactory


def run_benchmark(
    cache_mode: str,
    strategy_name: str,
    target: str,
    num_writes: int = 50000,
    num_keys: int = 50,
    **strategy_kwargs: Any,
) -> BenchmarkReport:

    ctx = setup_target(target, cache_mode, **strategy_kwargs)
    recorder = BenchmarkRecorder()
    ctx.strategy.attach_observer(recorder)
    operations = generate_write_operations(num_writes=num_writes, num_keys=num_keys)
    print(f"\nRunning benchmark for {strategy_name} (Target: {target})...")
    print(f"  Executing {len(operations)} writes across {num_keys} keys...")
    
    for artist_id, name in operations:
        key = f"artist:{artist_id}"
        payload = {"artist_id": artist_id, "name": name}
        start = perf_counter_ns()
        ctx.strategy.write(
            key=key,
            value=name,
            operation="update_artist",
            payload=payload,
            writer=lambda a_id=artist_id, n=name: ctx.writer_func(a_id, n),
            ttl=3600,
        )
        end = perf_counter_ns()
        response_time = end - start
        recorder.record_response_time(response_time)
        recorder.record_write()
    
    print("  Waiting for all writes to be persisted...")
    ctx.strategy.wait_until_idle()
    
    report = BenchmarkReport(recorder)
    
    ctx.cleanup()
    
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Cache Strategy Benchmarks")
    parser.add_argument(
        "--target", 
        type=str, 
        choices=["mock", "artist_service"], 
        default="mock",
        help="Target system to benchmark (mock or artist_service)"
    )
    parser.add_argument(
        "--writes", 
        type=int, 
        default=10000,
        help="Number of write operations to execute during the benchmark"
    )
    parser.add_argument(
        "--keys",
        type=int,
        default=10,
        help="Number of unique keys to write to during the benchmark"
    )
    args = parser.parse_args()

    print("\n" + "="*72)
    print(f"Cache Strategy Benchmark Suite - Target: {args.target}")
    print("="*72)
    
    results = []
    
    for cache_mode, strategy_cls in CacheStrategyFactory.available_strategies().items():

        strategy_name = strategy_cls.__name__

        kwargs = {}
        if strategy_cls.name == "write_back_batch":
            kwargs["batch_size"] = 100

        try:
            report = run_benchmark(
                cache_mode=cache_mode,
                strategy_name=strategy_name,
                target=args.target,
                num_writes=args.writes,
                num_keys=args.keys,
                **kwargs,
            )

            report.print_report(strategy_name)
            results.append((strategy_name, report))

        except Exception as e:
            print(f"Error benchmarking {strategy_name}: {e}")
            import traceback
            traceback.print_exc()
            
    if results:
        print("\n" + "="*105)
        print("Comparative Summary")
        print("="*105 + "\n")
        
        print(f"{'Strategy':<25} {'Resp Time p50':<15} {'Resp Time p95':<15} {'Stale p50':<15} {'Stale p95':<15} {'Amplification':<15}")
        print("-" * 105)
        
        for strategy_name, report in results:
            rt_p50 = report.get_response_time_p50()
            rt_p95 = report.get_response_time_p95()
            st_p50 = report.get_staleness_p50()
            st_p95 = report.get_staleness_p95()
            amp = report.get_write_amplification()
            print(f"{strategy_name:<25} {rt_p50:<15.2f} {rt_p95:<15.2f} {st_p50:<15.2f} {st_p95:<15.2f} {amp:<15.2f}")

if __name__ == "__main__":
    main()