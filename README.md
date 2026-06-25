# Cache Strategy Benchmarking Suite

A minimal benchmarking utility to compare the latency of various caching strategies.

## Purpose

In high-throughput applications, relying exclusively on transactional relational databases for every read and write query introduces severe performance bottlenecks. Transactional engines are engineered to prioritize structural integrity, complex indexing, and strict ACID compliance, all of which demand heavy CPU usage and disk I/O operations. Under heavy concurrent loads, repetitive read requests for "hot" data and structural database locks during updates create intense resource contention. This results in latency spikes, connection pool exhaustion, and degraded system responsiveness. 

Implementing an in-memory caching layer resolves this architectural pain point by intercepting traffic: it serves frequent queries directly from memory with $O(1)$ efficiency and decouples the application's write path, shielding the underlying transactional database from operational stress and ensuring predictable, sub-millisecond response times.

This repository provides a unified API interface to switch between different caching strategies — specifically Write-Through and asynchronous Write-Back architectures. Built with Flask, Redis, and PostgreSQL (utilizing the Chinook database schema), it tracks and logs request latencies under load to demonstrate the performance trade-offs of each caching model.

## Requirements

- Python 3.10+
- Redis server
- PostgreSQL database (with the `artist` table from the Chinook dataset)
- Docker and Docker Compose (recommended for local database and cache orchestration)

## Getting Started

### 1. Setup

Clone the repository, install the required dependencies and start the infrastructure:

```bash
git clone https://github.com/joseenricotavares/redis-write-back.git
cd redis-write-back

# Clone the database
git clone https://github.com/lerocha/chinook-database.git

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the Postgres and Redis dependencies with Docker Compose
docker compose up

```

### 2. Configure

Create a `.env` file in the project root to manage cache strategies and the api port:

```env
CACHE_MODE=write_back_basic
APP_HOST=0.0.0.0
APP_PORT=5555
```

### 3. Run

Start the application entrypoint in a second terminal:

```bash
python main.py
```

### 4. API Examples

#### Get Artist Profile (Read Path)

```http
GET /artists/51
```

Response:

```json
"Queen"
```

#### Update Artist Name (Write Path)

```http
POST /artists/1
Content-Type: application/json

{
  "name": "Led Zeppelin"
}
```

Response:

```json
"OK"
```

## Performance Monitoring

Latency logs are output directly to the server console after every transaction via Flask lifecycle hooks:

```text
Request to /artists/1 took 0.0012 seconds
```

## Source Code Structure

```text
src/
├── cache/
│   ├── backends/
│   │   ├── base.py          # Abstract base class for cache backends
│   │   ├── redis.py         # Redis implementation with serialization and queue support
│   │   └── __init__.py
│   ├── strategies/
│   │   ├── base.py          # Generic CacheStrategy contract
│   │   ├── write_back.py    # Asynchronous Write-Back implementations
│   │   ├── write_through.py # Synchronous Write-Through implementation
│   │   └── __init__.py
│   ├── factory.py           # Cache strategy factory abstraction
│   └── __init__.py
├── domain/
│   ├── artist/
│   │   ├── model.py         # Artist domain model
│   │   ├── service.py       # Artist domain service
│   │   ├── store.py         # PostgreSQL artist data access
│   │   └── __init__.py
│   └── __init__.py
├── services/
│   ├── base.py              # Domain service contract with execute()
│   └── builder.py           # Service builder / composition root
│   └── __init__.py
└── api/
    ├── app.py               # Flask application factory
    ├── routes.py            # Route registration
    └── __init__.py
```

## Benchmarks

The benchmarking suite evaluates the performance trade-offs between different caching strategies under simulated load.

### How to Run

You can run the benchmarking suite as a Python module. By default, it targets a mock backend, but you can specify the target environment:

```bash
python -m benchmark --target artist_service
```

**Optional arguments:**
* **`--writes`**: Number of write operations to execute (default: 10000).
* **`--keys`**: Number of unique keys to write to (default: 10).

### Metrics Explained

* **Response Time (μs)**: The latency experienced by the caller/application when issuing a write operation. Measured in percentiles (p50, p95). Lower values indicate a more responsive system.
* **Staleness (μs)**: The time gap between when a write is registered in the cache and when it is successfully persisted to the underlying database. Lower values indicate stronger data consistency.
* **Write Amplification**: The ratio of database persist operations to cache write operations (`persists / writes`). A value of `1.0` means every cache write triggers a database write. Values `< 1.0` indicate successful write collapsing or batching.

### Results

*Configuration: 10,000 writes across 10 unique keys targeting the `artist_service`.*

| Strategy | Response Time (p50) | Response Time (p95) | Staleness (p50) | Staleness (p95) | Amplification |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **WriteBackBasic** | 646.90 μs | 832.70 μs | ~5.6 sec | ~10.4 sec | 1.00 |
| **WriteBackVersioned**| 710.10 μs | 859.00 μs | 8.6 ms | 18.1 ms | 1.00 |
| **WriteBackBatch** | 638.10 μs | 778.80 μs | ~5.5 sec | ~10.0 sec | 1.00 |
| **WriteThrough** | 1702.70 μs | 2138.80 μs | 1.5 ms | 3.5 ms | 1.00 |

*(Note: Large microsecond values for staleness have been converted to milliseconds (ms) and seconds (sec) for readability).*

### Interpretation

* **The Latency/Consistency Trade-off**: As expected, **WriteThrough** guarantees near-instant consistency (lowest staleness at 1.5ms) but heavily penalizes the application's write path, resulting in the slowest response times (~1.7ms p50). 
* **Application Responsiveness**: All **Write-Back** variations effectively decouple the write path from the database I/O, cutting the application-facing latency by more than half (~640μs to ~710μs p50).
* **Eventual Consistency Lag**: The basic and batched Write-Back implementations show significant staleness (5 to 10 seconds), illustrating the eventual consistency window where the database lags behind the in-memory cache. 
* **The Versioned Sweet Spot**: **WriteBackVersioned** provides an excellent middle ground. It maintains the fast response times of a write-back architecture while keeping the database staleness relatively tight (~8.6ms).
* **Write Amplification**: All strategies currently show a 1.0 amplification. This indicates that, for this specific workload, all 10,000 writes were flushed to the database individually without collapsing redundant updates on the 10 hot keys.