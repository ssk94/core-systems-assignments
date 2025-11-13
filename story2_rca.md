1. Issue summary

A client sent one invoice batch, but the system stored it twice.  
Both rows had the same 'submission_id' and same payload.

Logs show that two workers tried to save the same 'submission_id'  
at almost the same time.

So the API is not fully protected against duplicates when many  
requests come together.

2. What caused the duplicate

2.1 Race between workers

This is the common pattern:

Worker A checks - no record found
Worker B checks - no record found
Worker A inserts new row
Worker B inserts new row

Because the check and insert are not done in one step,  
both workers think the record is new and both insert it.

2.2 Weak or missing unique rule

If the database does not have a unique rule on 'submission_id',  
it will happily accept two rows with same 'submission_id'.

Even if there is some rule, if the code retries in the wrong way,  
it may still create multiple entries that mean the same thing.

3. How to detect and prevent it

3.1 Detect duplicates

At the database level, add a unique index:

CREATE UNIQUE INDEX ... ON submissions(submission_id);

Then we know:

- If two requests try to store the same submission_id,
the second one will hit a unique index error.

We can log and monitor how often this happens.

3.2 Make the API repeat-safe

The main idea is simple:

For a given submission_id, we should process it only once.
If the same submission_id comes again, we should return
the same stored result, not create another row.

This is like a process-once rule.

In a real database such as PostgreSQL, I would use:

INSERT INTO submissions (submission_id, payload, ...)
VALUES (:submission_id, :payload, ...)
ON CONFLICT (submission_id) DO NOTHING
RETURNING *;

- If it returns a row → first time we see this submission_id

- If it returns nothing → row already exists; we then select it and return that

This pattern makes the endpoint safe to retry.
The client can send the same request again without causing duplicates.

4. What I built in the demo

In the /submit endpoint in app.py:

* First time a new submission_id is sent:

- I store it in a dictionary

- I return "status": "accepted"

* Next time the same submission_id is sent:

- I do not store it again

- I return "status": "duplicate"

- I return the same stored record

I also return a request_id so each HTTP call can still be tracked,
even though the logical submission is the same.

This is a small in-memory example of a repeat-safe and
duplicate-proof behavior.

5. Conclusion

The duplicate records happened because two workers could insert
the same logical submission at the same time, and there was no strong
“only once” rule for submission_id.

By:

- Treating submission_id as a unique key

- Adding a unique index in the database

- Using a process-once rule in the API

we can make the endpoint safe to retry and avoid duplicates,
even when many requests are sent in parallel.