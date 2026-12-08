State: working

# Report: cancel-key (branch `work/cancel-key`), 2026-12-07 evening

Two decisions of the author: the cancel key means **stop everything in that session**
(its agents too, and a session that is asking).

## Where I am (kept current: the PC crashed at 20:26, nothing was written before it)

Plan, one commit each, a failing test first:

1. Several agents: the agents get a stop file of their own (`$CS_RUN/stop/<session>+agents`),
   which only the hub takes away, once every agent of the session has ended. The session's
   own file (`stop/<session>`) is still taken by its own next step, which is how the hub
   knows that step was refused. `hooks/stop.sh` and the hub change together.
2. "Stopping" stays shown until the stop is over, "Stopped" then: when the session's own step
   is refused and no agent is left; with only an agent at work, when that agent ends (the
   session's file is then kept a little longer, for the turn the agent's notice starts);
   when its turn ends by itself.
3. The cancel key while a session asks: its open requests are refused with `interrupt`, and the
   stop is set as for a busy session.
4. A lab run (haiku in tmux, a hub of its own) for the agent cases and the prompt case.

Done so far: nothing committed yet.

## 1. Built

## 2. Pictures and numbers

## 3. Choices I made

## 4. Proposed text for `TODO.md` and `docs/dev/features.md`

## 5. Not checked, and for other sessions
