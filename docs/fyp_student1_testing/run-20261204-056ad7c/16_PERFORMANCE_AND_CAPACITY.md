# Performance and capacity

Fresh small GPU validation timing and allocated memory are in `raw/yolo_subset.json`; this is not a full NFR-02 benchmark. Historical isolated O1 capacity record `backend/runs/o1/capacity.json` reports 500 garments, 1,000 outfits, 2,000 memberships, ten calls per selected query; garment-list p95 49.55 ms and outfit-list p95 104.228 ms in that historical setup. It does not cover all endpoints, concurrency, cold behavior, current Assistant capacity or approved workload. No new capacity or API latency benchmark was run.
