# Evidence

One pasted proof per Definition-of-Done checkbox (§6 of the brief). Fill each
section with real command output/log lines as you complete that piece —
don't leave this until the end.

## 1. Vision output schema-validated, invalid responses retried then flagged

```
$ pytest tests/test_matching.py -v -k "vision_output or confidence or subject"
<paste actual output here>
```

## 2. Low-confidence classifications flagged, not accepted

```
<paste a log line from app/vision.py showing "flagging for review" on a real run>
```

## 3. Batch job with retries, progress tracking

```
$ curl -X POST http://localhost:8000/images/process-batch
<paste JSON response showing processed/failed counts>
```

## 4. Cost tracked per call

```
$ curl http://localhost:8000/images/costs
<paste JSON response>
```

## 5. Embeddings stored, posts return ranked suggestions

```
$ curl http://localhost:8000/posts/1/images
<paste JSON response showing ranked_candidates>
```

## 6. Mismatch guard rejects category mismatches (wolf-on-fox-post)

```
$ pytest tests/test_matching.py -v -k "wolf_on_fox"
<paste actual output>
```

## 7. "No confident match" case with reasons

```
<paste a curl transcript of a post with no good image match, showing
accepted: false and the similarity-below-threshold reason>
```

## 8. Review API: approve/reject/inspect

```
$ curl http://localhost:8000/review
$ curl -X POST http://localhost:8000/review/1 -d '{"decision":"approve"}' -H "Content-Type: application/json"
<paste both outputs>
```

## 9. Automated tests green

```
$ pytest -v
<paste full output, all passing>
```

## 10. Eval: top-1 precision

```
$ python -m scripts.eval
<paste final "Top-1 precision: XX% (n/n)" line>
```
