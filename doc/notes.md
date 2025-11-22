# Summary notes

Interaction patter between player and engine is:

- The game progresses in steps.
- The player can decide the length of the step, *alternatively* the step length is fixed and the player only decides the number of steps to perform. There is a maximum number of steps that can be performed in one shot (this will be determined also based on technical considerations.)
- The engine performs the steps and generates the events. Tracker track the events and provide cumulative totals. 
- The game has a client-server architecture, where the client is a React WebApp (or native) and the server is a FastAPI application
- The engine must not accumulate events indefinitely. At the same time we must not allow a failed HTTP request to make the player lose something. So we must create mechanisms to ensure that data is removed after the client acknowledges its reception (maybe with some kind of watermark). Also the "go on" message by the client must contain an indication of the watermark so if the client accidentally triggers two post requests, one is discarded as it's stale. To do this the server must also handle requests arriving almost concurrently to make the game progress, and ignore one of the requests. The "go on" message by the client contains the number of steps.
- Cumulative totals are tracked according to the granularity requested by the player. So suppose the player first asks to do 10 steps, then 1 step, then 100 steps, the server (and the game engine) must track 3 increments: one with the total for the 10 steps, one with the total for the 1 step, and another for the 100 steps. The "watermark" mentioned before might in fact just be the "increment number", assuming every "go on" message causes one increment. This is also a safe way of deleting old data as the "go on" message will contain the "starting from" increment number that must match the current increment number on the server. The server then knows that the client already got all previous increment numbers and can safely delete them. This avoids the server memory growing too big.
- Multiple players can interact with the engine, but each player only interacts with its own game. Each game is isolated by other games.
- A player can have multiple games active at once.
- The server API must be protected with a key. It might be a JWT or another suitable authentication token.


 

