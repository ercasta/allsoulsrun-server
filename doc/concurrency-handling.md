# Concurrency Handling

## Overview

The server must handle concurrent and duplicate requests gracefully to ensure:
1. No duplicate game state updates
2. Predictable increment numbers
3. No data loss
4. Proper client recovery

This document describes the mechanisms used to handle concurrent requests.

---

## The Concurrency Problem

### Scenario 1: Duplicate Requests
```
Client sends: POST /games/123/advance {steps: 10, from_increment: 5}
  ↓
Network is slow, client doesn't get response
  ↓
Client retries: POST /games/123/advance {steps: 10, from_increment: 5}
```

**Without protection:** Both requests execute, creating increments 6 and 7, advancing 20 steps instead of 10.

### Scenario 2: Near-Simultaneous Requests
```
User clicks "advance" button multiple times quickly
  ↓
Request A: POST /games/123/advance {steps: 10, from_increment: 5}
Request B: POST /games/123/advance {steps: 10, from_increment: 5}
  ↓
Both arrive at server nearly simultaneously
```

**Without protection:** Race condition, unpredictable results.

---

## Protection Mechanisms

### 1. Increment Continuity Check

**Principle:** The `from_increment` parameter must exactly match the game's `current_increment`.

```python
def advance_game(game_id: UUID, request: AdvanceGameRequest):
    game_state = get_game_state(game_id)
    
    # Check increment continuity
    if request.from_increment != game_state.game.current_increment:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Increment mismatch",
                "expected": game_state.game.current_increment,
                "received": request.from_increment
            }
        )
    
    # Continue processing...
```

**Effect:**
- Only requests with the correct current increment can proceed
- Stale/duplicate requests are immediately rejected
- Client knows the game has progressed and can resync

**Client Handling:**
```javascript
try {
  const result = await advanceGame(gameId, {
    steps: 10,
    from_increment: currentIncrement
  });
  
  // Update local state
  currentIncrement = result.increment_number;
  
} catch (error) {
  if (error.status === 409) {
    // Increment mismatch - game has progressed
    // Fetch current game state and resync
    await resyncGame(gameId);
  }
}
```

---

### 2. Processing Lock

**Principle:** Only one request can process a game at a time.

```python
class GameState:
    processing_lock: bool = False
    processing_request_id: str | None = None
    processing_started_at: datetime | None = None

def advance_game(game_id: UUID, request: AdvanceGameRequest):
    game_state = get_game_state(game_id)
    
    # Try to acquire lock
    if game_state.processing_lock:
        # Check if lock is stale (optional timeout)
        if is_lock_stale(game_state.processing_started_at):
            release_lock(game_state)
        else:
            raise HTTPException(
                status_code=423,  # Locked
                detail="Game is currently being processed"
            )
    
    # Acquire lock
    request_id = generate_request_id()
    game_state.processing_lock = True
    game_state.processing_request_id = request_id
    game_state.processing_started_at = datetime.utcnow()
    
    try:
        # Process game
        result = execute_game_steps(game_state, request)
        return result
    finally:
        # Always release lock
        game_state.processing_lock = False
        game_state.processing_request_id = None
        game_state.processing_started_at = None
```

**Effect:**
- Concurrent requests are blocked while one is processing
- Client receives `423 Locked` and can retry
- Prevents race conditions in state updates

**Lock Timeout:**
```python
LOCK_TIMEOUT_SECONDS = 30  # Release stale locks after 30 seconds

def is_lock_stale(started_at: datetime) -> bool:
    if started_at is None:
        return False
    elapsed = (datetime.utcnow() - started_at).total_seconds()
    return elapsed > LOCK_TIMEOUT_SECONDS
```

---

### 3. Request Deduplication (Optional)

**Principle:** Use client-provided request IDs to detect exact duplicates.

```python
class AdvanceGameRequest(BaseModel):
    steps: int
    from_increment: int
    request_id: str | None = None  # Optional client-generated ID

class GameState:
    recent_request_ids: set[str] = field(default_factory=set)
    
def advance_game(game_id: UUID, request: AdvanceGameRequest):
    game_state = get_game_state(game_id)
    
    # Check for duplicate request
    if request.request_id and request.request_id in game_state.recent_request_ids:
        # This is a duplicate - return cached result if available
        cached_result = get_cached_increment(game_state, request.request_id)
        if cached_result:
            return cached_result
    
    # Process new request
    result = process_advance(game_state, request)
    
    # Cache request ID
    if request.request_id:
        game_state.recent_request_ids.add(request.request_id)
        # Limit cache size
        if len(game_state.recent_request_ids) > 100:
            game_state.recent_request_ids.pop()
    
    return result
```

**Client Usage:**
```javascript
import { v4 as uuidv4 } from 'uuid';

const requestId = uuidv4();
const result = await advanceGame(gameId, {
  steps: 10,
  from_increment: currentIncrement,
  request_id: requestId
});
```

**Benefits:**
- Exact duplicate detection
- Can return cached response immediately
- Useful for network retry scenarios

---

## Complete Request Flow

```python
async def advance_game(
    game_id: UUID,
    request: AdvanceGameRequest,
    player_id: UUID  # From JWT token
) -> AdvanceGameResponse:
    
    # 1. Get game state
    game_state = get_game_state(game_id)
    
    # 2. Validate ownership
    if game_state.game.player_id != player_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # 3. Check for duplicate request (optional)
    if request.request_id and request.request_id in game_state.recent_request_ids:
        cached = get_cached_result(game_state, request.request_id)
        if cached:
            return cached
    
    # 4. Check increment continuity
    if request.from_increment != game_state.game.current_increment:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "Increment mismatch",
                "expected": game_state.game.current_increment,
                "received": request.from_increment
            }
        )
    
    # 5. Try to acquire processing lock
    if game_state.processing_lock:
        if is_lock_stale(game_state.processing_started_at):
            release_lock(game_state)
        else:
            raise HTTPException(
                status_code=423,
                detail="Game is currently being processed. Please retry."
            )
    
    # 6. Acquire lock
    acquire_lock(game_state, request.request_id or generate_request_id())
    
    try:
        # 7. Execute game steps
        events = engine_service.execute_steps(
            game_state.game,
            request.steps
        )
        
        # 8. Update tracker
        new_tracker = tracker_service.apply_events(
            game_state.game.current_tracker,
            events
        )
        
        # 9. Create increment
        new_increment_number = game_state.game.current_increment + 1
        increment = Increment(
            increment_number=new_increment_number,
            game_id=game_id,
            steps_executed=request.steps,
            step_length=game_state.game.step_length,
            events=events,
            tracker_snapshot=new_tracker,
            total_steps_executed=game_state.game.total_steps_executed + request.steps,
            timestamp=datetime.utcnow()
        )
        
        # 10. Store increment
        game_state.increments[new_increment_number] = increment
        
        # 11. Update game state
        game_state.game.current_increment = new_increment_number
        game_state.game.total_steps_executed += request.steps
        game_state.game.current_tracker = new_tracker
        game_state.game.last_played_at = datetime.utcnow()
        
        # 12. Cleanup old increments
        cleanup_acknowledged_increments(game_state, request.from_increment)
        
        # 13. Cache request ID
        if request.request_id:
            cache_request_result(game_state, request.request_id, increment)
        
        # 14. Build response
        response = AdvanceGameResponse(
            game_id=game_id,
            increment_number=increment.increment_number,
            steps_executed=increment.steps_executed,
            step_length=increment.step_length,
            events=[map_event_to_response(e) for e in events],
            tracker=map_tracker_to_response(new_tracker),
            total_steps_executed=increment.total_steps_executed,
            timestamp=increment.timestamp
        )
        
        return response
        
    finally:
        # 15. Always release lock
        release_lock(game_state)
```

---

## Client Retry Strategy

### Recommended Client Pattern

```javascript
async function advanceGameWithRetry(gameId, steps, currentIncrement, maxRetries = 3) {
  const requestId = uuidv4();
  
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      const result = await fetch(`/api/v1/games/${gameId}/advance`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          steps,
          from_increment: currentIncrement,
          request_id: requestId  // Same ID for all retries
        })
      });
      
      if (result.ok) {
        return await result.json();
      }
      
      if (result.status === 409) {
        // Increment mismatch - resync and don't retry
        await resyncGame(gameId);
        throw new Error('Game state changed, resynced');
      }
      
      if (result.status === 423) {
        // Locked - wait and retry
        await sleep(1000 * (attempt + 1));  // Exponential backoff
        continue;
      }
      
      throw new Error(`HTTP ${result.status}`);
      
    } catch (error) {
      if (attempt === maxRetries - 1) {
        throw error;
      }
      await sleep(1000 * (attempt + 1));
    }
  }
}
```

---

## Testing Concurrency

### Test Cases

1. **Duplicate Request Detection**
```python
def test_duplicate_request_rejected():
    # Send first request
    response1 = advance_game(game_id, steps=10, from_increment=0)
    assert response1.increment_number == 1
    
    # Send duplicate request
    with pytest.raises(HTTPException) as exc:
        advance_game(game_id, steps=10, from_increment=0)
    assert exc.value.status_code == 409
```

2. **Concurrent Request Handling**
```python
async def test_concurrent_requests():
    # Simulate two requests arriving simultaneously
    task1 = asyncio.create_task(
        advance_game(game_id, steps=10, from_increment=0)
    )
    task2 = asyncio.create_task(
        advance_game(game_id, steps=10, from_increment=0)
    )
    
    results = await asyncio.gather(task1, task2, return_exceptions=True)
    
    # One succeeds, one gets 423 Locked or 409 Conflict
    assert any(isinstance(r, AdvanceGameResponse) for r in results)
    assert any(isinstance(r, HTTPException) for r in results)
```

3. **Lock Timeout Recovery**
```python
async def test_lock_timeout():
    # Simulate stuck request
    game_state.processing_lock = True
    game_state.processing_started_at = datetime.utcnow() - timedelta(seconds=60)
    
    # New request should clear stale lock and proceed
    response = advance_game(game_id, steps=10, from_increment=0)
    assert response.increment_number == 1
```

---

## Summary

**Key Mechanisms:**
1. **Increment Continuity** - Rejects stale/duplicate requests
2. **Processing Lock** - Prevents concurrent modifications
3. **Request Deduplication** - Handles exact duplicates gracefully

**Result:**
- Safe concurrent request handling
- Predictable game state progression
- Robust client recovery mechanisms
- No data loss or corruption
