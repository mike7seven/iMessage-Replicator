# iMessage Safe Replication & Search System

A production-ready system for safely replicating your iMessage database and making it searchable in your Life Operating System (LOS).

## 🎯 Overview

This system provides:

- **Safe Database Replication**: Read-only copy of your iMessage database with integrity checks
- **Basic Memory Integration**: Export conversations to markdown for LOS
- **Attachment Catalog**: Metadata catalog of all attachments (without copying 40GB+ of files)
- **Powerful Search**: CLI tool for full-text message search
- **Auto-Sync**: Hourly automatic replication via LaunchAgent

## 📁 Directory Structure

```
~/iMessage-Replicas/           # Replica storage
├── current/
│   └── chat.db               # Latest replica
├── snapshots/                # Timestamped backups (10 most recent)
│   └── chat-20250119_143000.db
├── sync_state.json           # Last sync information
└── attachments_catalog.json  # Attachment metadata

~/Messages/                    # LOS integration
└── sync/                      # Exported markdown conversations
    ├── John-Doe-20250119.md
    └── Project-Team-20250119.md
```

## 🚀 Quick Start

### 1. First Replica Creation

Create your first safe replica of the iMessage database:

```bash
cd ~/iMessage-Replicator
python3 scripts/safe_message_replicator.py
```

This will:
- Copy `~/Library/Messages/chat.db` to `~/iMessage-Replicas/current/chat.db`
- Verify integrity with SQLite PRAGMA checks
- Create a timestamped snapshot
- Show database statistics (message count, size, etc.)

**Expected output:**
```
============================================================
iMessage Safe Replicator
============================================================

✓ Directory structure verified at /Users/you/iMessage-Replicas
✓ Production database found at /Users/you/Library/Messages/chat.db

Verifying production database integrity...
✓ Integrity check passed for chat.db

============================================================
DATABASE STATISTICS
============================================================
Database Size:    356.42 MB (373,661,696 bytes)
Messages:         45,231
Contacts:         342
Conversations:    287
Attachments:      8,934
============================================================

Copying database from production to replica...
✓ Database copied successfully
✓ Integrity check passed for chat.db

Creating snapshot: chat-20250119_143522.db
✓ Snapshot created successfully
✓ Snapshot cleanup complete (keeping 1 most recent)
✓ Sync state saved

============================================================
REPLICATION COMPLETE
============================================================
Last sync:        2025-01-19T14:35:22
Current replica:  /Users/you/iMessage-Replicas/current/chat.db
Latest snapshot:  chat-20250119_143522.db
============================================================
```

### 2. Enable Auto-Sync (Optional but Recommended)

Install the LaunchAgent to automatically sync every hour:

```bash
cd ~/iMessage-Replicator/launchagents
./install_launchagent.sh
```

This sets up automatic replication that runs:
- Every hour
- At system startup

Check logs at:
- `/tmp/imessage-sync.log` (standard output)
- `/tmp/imessage-sync.error.log` (errors)

### 3. Export Messages to Basic Memory

Export recent conversations to markdown:

```bash
# Last 7 days (default)
python3 scripts/messages_to_memory.py

# Last 30 days
python3 scripts/messages_to_memory.py --days 30

# Specific contact
python3 scripts/messages_to_memory.py --contact "John Doe"

# Date range
python3 scripts/messages_to_memory.py --from-date "2025-01-01" --to-date "2025-01-15"

# Export everything (careful - creates many files!)
python3 scripts/messages_to_memory.py --all
```

**Output location:** `~/Messages/sync/`

**File format:**
```markdown
# Messages with John Doe

**Period:** 2025-01-12 09:23:14 to 2025-01-19 16:42:08
**Message Count:** 47
**Chat ID:** +15551234567

---

**2025-01-12 09:23:14** - Me:
> Hey, are we still meeting at 2pm?

**2025-01-12 09:25:32** - +15551234567:
> Yes! See you then.
```

### 4. Search Messages

Search across all your messages:

```bash
# Simple search
python3 scripts/search_messages.py --query "deadline"

# Search with contact filter
python3 scripts/search_messages.py --query "project" --contact "John"

# Search by date range
python3 scripts/search_messages.py --query "meeting" --from-date "2025-01-01"

# Last 7 days only
python3 scripts/search_messages.py --query "urgent" --days 7

# Export as JSON
python3 scripts/search_messages.py --query "invoice" --json

# Limit results
python3 scripts/search_messages.py --query "deadline" --limit 50
```

### 5. Create Attachment Catalog

Generate a catalog of all attachment metadata (without copying files):

```bash
python3 scripts/catalog_attachments.py
```

Output: `~/iMessage-Replicas/attachments_catalog.json`

**Catalog structure:**
```json
{
  "generated_at": "2025-01-19T14:45:00",
  "summary": {
    "total_attachments": 8934,
    "total_size_gb": 40.7,
    "linked_to_messages": 8901,
    "top_mime_types": [
      {"type": "image/jpeg", "count": 4523},
      {"type": "image/png", "count": 2341}
    ]
  },
  "attachments": [
    {
      "attachment_id": 1,
      "filename": "~/Library/Messages/Attachments/2e/14/B3F.../IMG_1234.jpg",
      "mime_type": "image/jpeg",
      "size_bytes": 2458392,
      "size_mb": 2.34,
      "message_rowid": 12345,
      "created_date": "2025-01-15T10:23:45"
    }
  ]
}
```

## 🛠️ Advanced Usage

### Using with Claude (LOS Integration)

Use the slash command for interactive sync:

```
/messages-sync
```

Claude will:
1. Verify replica exists and is recent
2. Prompt for sync options
3. Run the export
4. Show summary of exported conversations

### Manual Sync Management

```bash
# Just show stats, don't copy
python3 scripts/safe_message_replicator.py --stats-only

# Use custom paths
python3 scripts/safe_message_replicator.py \
  --production-db /path/to/chat.db \
  --replica-base /path/to/replicas

# Export to custom directory
python3 scripts/messages_to_memory.py \
  --output-dir ~/Documents/Messages
```

### Search Tips

```bash
# Case-insensitive (automatic)
python3 scripts/search_messages.py --query "URGENT"  # finds "urgent", "Urgent", etc.

# Phone numbers work
python3 scripts/search_messages.py --contact "+15551234567"

# Email addresses work
python3 scripts/search_messages.py --contact "john@example.com"

# Combine multiple filters
python3 scripts/search_messages.py \
  --query "project alpha" \
  --contact "Sarah" \
  --days 30 \
  --limit 20
```

## 🔒 Safety Features

### Read-Only Production Access

All scripts connect to the production database in **read-only mode**:

```python
conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
```

This prevents ANY writes to your production iMessage database.

### Integrity Verification

Every copy operation is followed by SQLite integrity checks:

```sql
PRAGMA integrity_check
```

If integrity fails, the operation is aborted and you're notified.

### Snapshot History

The system keeps 10 most recent snapshots:
- Automatic cleanup of old snapshots
- Each snapshot is integrity-verified
- Timestamped for easy identification

### Error Handling

- Database locked? Script waits and retries
- Corruption detected? Operation aborted
- Permission denied? Clear error message
- Disk full? Copy operation fails safely

## 📊 Database Schema Reference

### Key Tables

- **message**: All message text, timestamps, metadata
- **handle**: Contacts (phone numbers, emails)
- **chat**: Conversations
- **chat_message_join**: Links messages to chats
- **attachment**: File metadata (paths, sizes, types)

### Apple Timestamp Conversion

Apple uses seconds since 2001-01-01. Scripts automatically convert:

```python
apple_timestamp = message_date / 1_000_000_000  # Nanoseconds → seconds
unix_timestamp = apple_timestamp + 978307200     # Add Apple epoch offset
readable_date = datetime.fromtimestamp(unix_timestamp)
```

## 🔧 Troubleshooting

### "Production database not found"

- **Cause**: Not running on macOS or Messages app not configured
- **Solution**: This system requires macOS with Messages.app

### "Cannot read production database"

- **Cause**: Permission issue
- **Solution**:
  ```bash
  ls -la ~/Library/Messages/chat.db
  # Ensure file is readable by your user
  ```

### "Replica is stale"

- **Cause**: Replica hasn't been updated recently
- **Solution**:
  ```bash
  python3 scripts/safe_message_replicator.py
  ```

### "Database is locked"

- **Cause**: Messages.app is actively writing
- **Solution**: Script will retry, or close Messages.app temporarily

### LaunchAgent not running

Check status:
```bash
launchctl list | grep imessage-sync
```

View logs:
```bash
tail -f /tmp/imessage-sync.log
tail -f /tmp/imessage-sync.error.log
```

Reload:
```bash
launchctl unload ~/Library/LaunchAgents/com.los.imessage-sync.plist
launchctl load ~/Library/LaunchAgents/com.los.imessage-sync.plist
```

## 🗂️ File Locations

| File | Location | Purpose |
|------|----------|---------|
| Production DB | `~/Library/Messages/chat.db` | Original iMessage database (READ ONLY) |
| Replica DB | `~/iMessage-Replicas/current/chat.db` | Safe working copy |
| Snapshots | `~/iMessage-Replicas/snapshots/` | Timestamped backups |
| Sync State | `~/iMessage-Replicas/sync_state.json` | Last sync metadata |
| Attachments Catalog | `~/iMessage-Replicas/attachments_catalog.json` | Attachment metadata |
| Exported Messages | `~/Messages/sync/` | Markdown conversation files |
| LaunchAgent | `~/Library/LaunchAgents/com.los.imessage-sync.plist` | Auto-sync configuration |
| Logs | `/tmp/imessage-sync.log` | Auto-sync output |

## 📝 Maintenance

### Check Sync Status

```bash
cat ~/iMessage-Replicas/sync_state.json | python3 -m json.tool
```

### Manual Snapshot Cleanup

Snapshots auto-cleanup (keeps 10), but to manually remove old ones:

```bash
cd ~/iMessage-Replicas/snapshots
ls -lt  # List by date
rm chat-TIMESTAMP.db  # Remove specific snapshot
```

### Reset Everything

To start fresh (careful - deletes all replicas and snapshots):

```bash
rm -rf ~/iMessage-Replicas
rm -rf ~/Messages/sync
# Then run safe_message_replicator.py again
```

## 🎓 Best Practices

1. **Run first sync manually** to verify everything works
2. **Enable LaunchAgent** for automatic hourly updates
3. **Export selectively** - use date ranges and contact filters
4. **Check logs periodically** - especially after setup
5. **Keep snapshots** - they're your backup history
6. **Don't modify replica directly** - always regenerate from production
7. **Use search before export** - find exactly what you need first

## 🔐 Privacy & Security

- **All processing is local** - no data leaves your machine
- **Read-only access** to production database
- **No network connections** - pure SQLite operations
- **Markdown exports** are plain text - easy to encrypt if needed
- **Attachment catalog** only stores metadata, not files

## 📞 Support

For issues or questions:

1. Check troubleshooting section above
2. Review logs: `/tmp/imessage-sync.log` and `/tmp/imessage-sync.error.log`
3. Verify replica with: `python3 scripts/safe_message_replicator.py --stats-only`
4. Test search with simple query: `python3 scripts/search_messages.py --query "test"`

## 🚧 What This System Does NOT Do

- ❌ Does NOT modify your production iMessage database
- ❌ Does NOT copy the 40GB+ Attachments folder
- ❌ Does NOT send any data over the network
- ❌ Does NOT require any third-party services
- ❌ Does NOT run when battery is low (LaunchAgent respects power management)

## ✅ What This System DOES Do

- ✅ Creates safe, verified replicas of your message database
- ✅ Exports conversations to searchable markdown
- ✅ Catalogs attachment metadata
- ✅ Provides powerful search capabilities
- ✅ Integrates with your Life Operating System
- ✅ Runs automatically in the background
- ✅ Maintains integrity with SQLite verification
- ✅ Keeps 10 most recent snapshot backups

---

**Built for the Life Operating System (LOS)**
*Safe. Searchable. Always in sync.*
