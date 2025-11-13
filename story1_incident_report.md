1. Issue summary

The audit team ran the replay tool twice on the same batch of events.  
They expected both runs to give the same result.  
Instead, they saw:

- Different record counts
- Some IDs missing in one run but present in the other

This means the replay is not giving a stable result for the same input.

2. What I think caused the issue

2.1 Events are not applied in a fixed order

If the SQL query for replay does not have an `ORDER BY` clause,  
the database can return rows in any order.

If the code applies events in the order received and uses logic like:

- "last event wins", or  
- "add / subtract amounts as they come"

then a different order can give a different final state.

So, the first possible reason is:

- The replay depends on event order, but the event order is not fixed.

2.2 Replay may not be “play from scratch”

If the replay job updates existing rows instead of building a fresh result,  
then running the replay again can change the data.

Example:

- First replay partially runs and stops
- Second replay continues from that half-updated state

Now the final state depends on how many times we ran the replay,  
not only on the events.

2.3 Replay may be reading live changing data

If the replay reads from tables that are still getting new events,  
then run 1 and run 2 might actually see different input, even if  
the date filter looks the same.

Some events may be late, corrected, or deleted between runs.

3. How I would confirm this

Step 1: Check the SQL query and code

- Look at the replay query and see if it uses:

ORDER BY account_id, event_time, sequence_number

Check the code:

- Does it start from an empty output table?

- Or does it update existing rows?

If there is no fixed order or clean rebuild, that matches the issue.

Step 2: Compare the event sets from both runs

For a given batch:

1. Export all events for run 1 with a fixed order:
SELECT * FROM events
WHERE replay_batch = :batch
ORDER BY account_id, event_time, event_id;

2. Do the same for run 2.

3. Compare:

- Total count

- Differences in IDs

If inputs are not the same, the problem is the changing data.
If inputs are the same, the problem is the replay logic.

Step 3: Make a small test case

Take a tiny set of events, put them in a JSON file, and write a small script:

- Load the same file

- Replay it multiple times

- Print final result and a checksum each time

If the output or checksum changes between runs on the same file,
then the replay logic is not stable.

4. Long term fix
4.1 Always apply events in a fixed order

Make sure every replay:

* Sorts all events by:

- account_id

- timestamp

- sequence

This makes sure we always apply them in the same way.

4.2 Rebuild from scratch for that batch

Treat replay like this:

- Start from empty result for that batch

- Apply all events

- Write the final state

Do not rely on partial old data.
This makes it closer to “play once from clean start”.

4.3 Use a stable snapshot or export

For audits, the input should not change in the middle.
So:

- Either read from a snapshot/export created at a fixed time, or

- Run replay in a transaction that sees a fixed view of data

4.4 Add a checksum

After replay:

- Take the final summary (like account → balance map)

- Turn it into a stable JSON string

- Create a hash (checksum)

For the same input and same code,
this checksum should always be the same.

This is shown in the small /replay endpoint in the code.


5. Conclusion

The replay gives different results because:

The order of events is not fixed

The replay might not start from a clean state

The input data might be changing

By fixing the order, rebuilding from scratch, and using a checksum,
we can make sure the replay gives the same result for the same input,
which is what the audit team needs.

