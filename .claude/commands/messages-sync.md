---
description: Sync iMessage conversations to Basic Memory
---

# iMessage to Basic Memory Sync

You are helping the user sync their iMessage conversations to their Life Operating System (LOS) Basic Memory.

## Your Task

1. **Verify the replica database exists and is recent:**
   - Check if `~/iMessage-Replicas/current/chat.db` exists
   - Check the last sync time from `~/iMessage-Replicas/sync_state.json`
   - If replica doesn't exist or is older than 24 hours, suggest running the replicator first

2. **Prompt the user for sync options:**

   Present these options clearly:

   ```
   How would you like to sync your messages to Basic Memory?

   1. All recent messages (last 7 days)
   2. Specific contact or conversation
   3. Custom date range
   4. Export everything to Basic Memory
   5. Search and export specific messages

   Please select an option (1-5):
   ```

3. **Based on user selection, run the appropriate command:**

   - **Option 1** (Last 7 days):
     ```bash
     python3 ~/iMessage-Replicator/scripts/messages_to_memory.py --days 7
     ```

   - **Option 2** (Specific contact):
     Ask for the contact name/number, then:
     ```bash
     python3 ~/iMessage-Replicator/scripts/messages_to_memory.py --contact "CONTACT_NAME" --days 30
     ```

   - **Option 3** (Custom date range):
     Ask for from-date and to-date, then:
     ```bash
     python3 ~/iMessage-Replicator/scripts/messages_to_memory.py --from-date "YYYY-MM-DD" --to-date "YYYY-MM-DD"
     ```

   - **Option 4** (Export all):
     Warn this may create many files, then:
     ```bash
     python3 ~/iMessage-Replicator/scripts/messages_to_memory.py --all
     ```

   - **Option 5** (Search first):
     Ask for search query, then show results:
     ```bash
     python3 ~/iMessage-Replicator/scripts/search_messages.py --query "SEARCH_TERM"
     ```
     Then ask if they want to export those conversations.

4. **Show a summary of what was exported:**
   - Number of conversations exported
   - Total messages exported
   - Location of the markdown files (`~/Messages/sync/`)
   - Reminder that these are now searchable via Basic Memory

5. **Optionally offer to:**
   - Create the attachment catalog if it doesn't exist
   - Run another export with different filters
   - Search the exported messages

## Important Notes

- Always use the replica database, NEVER the production database
- If the replica is missing, guide user to run: `python3 ~/iMessage-Replicator/scripts/safe_message_replicator.py`
- Exported files go to `~/Messages/sync/` by default
- Each conversation is exported to a separate markdown file
- Messages are now searchable through Basic Memory's search functionality

## Example Interaction

```
User: /messages-sync