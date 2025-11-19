# Quick Start Guide

Get up and running with the iMessage Safe Replication & Search System in 5 minutes.

## Prerequisites

- **macOS** with Messages.app configured
- **Python 3.7+** (pre-installed on macOS)
- **Full Disk Access** granted to Terminal (System Preferences → Security & Privacy)

## Step-by-Step Setup

### 1. Verify Installation (30 seconds)

```bash
cd ~/iMessage-Replicator
python3 scripts/verify_installation.py
```

This checks:
- ✓ Python version
- ✓ Production database access
- ✓ Project structure
- ✓ Script permissions

### 2. Create First Replica (1 minute)

```bash
python3 scripts/safe_message_replicator.py
```

**What happens:**
- Copies `~/Library/Messages/chat.db` → `~/iMessage-Replicas/current/chat.db`
- Verifies integrity with SQLite checks
- Creates timestamped snapshot
- Shows database stats

**Expected output:**
```
============================================================
DATABASE STATISTICS
============================================================
Database Size:    356.42 MB
Messages:         45,231
Contacts:         342
Conversations:    287
============================================================
```

### 3. Enable Auto-Sync (1 minute) - OPTIONAL

```bash
cd launchagents
./install_launchagent.sh
```

This sets up automatic replication every hour.

**Verify it's running:**
```bash
launchctl list | grep imessage-sync
```

**Check logs:**
```bash
tail -f /tmp/imessage-sync.log
```

### 4. Export Messages to Basic Memory (30 seconds)

```bash
# Export last 7 days (default)
python3 scripts/messages_to_memory.py

# Or export last 30 days
python3 scripts/messages_to_memory.py --days 30

# Or specific contact
python3 scripts/messages_to_memory.py --contact "John Doe"
```

**Output location:** `~/Messages/sync/`

**Check exports:**
```bash
ls -lh ~/Messages/sync/
```

### 5. Search Your Messages (10 seconds)

```bash
# Simple search
python3 scripts/search_messages.py --query "deadline"

# Search with filters
python3 scripts/search_messages.py --query "meeting" --days 7

# Search specific contact
python3 scripts/search_messages.py --query "project" --contact "Sarah"
```

### 6. Create Attachment Catalog (30 seconds) - OPTIONAL

```bash
python3 scripts/catalog_attachments.py
```

**Output:** `~/iMessage-Replicas/attachments_catalog.json`

This catalogs all your attachments WITHOUT copying the 40GB+ of files.

## You're Done! 🎉

Your iMessage system is now:
- ✅ Safely replicated
- ✅ Searchable
- ✅ Integrated with Basic Memory
- ✅ Auto-syncing (if enabled)

## What's Next?

### Use Claude Integration

In Claude Code:
```
/messages-sync
```

Interactive prompts guide you through sync options.

### Daily Workflow

```bash
# Check if replica is up to date
python3 scripts/safe_message_replicator.py --stats-only

# Export recent conversations
python3 scripts/messages_to_memory.py --days 7

# Search for something
python3 scripts/search_messages.py --query "important"
```

### Advanced Usage

See [Messages/README.md](Messages/README.md) for:
- Custom date ranges
- Advanced search filters
- Attachment catalog usage
- Troubleshooting
- Best practices

## Common Commands

```bash
# Update replica manually
python3 scripts/safe_message_replicator.py

# Export all messages (warning: creates many files!)
python3 scripts/messages_to_memory.py --all

# Export specific date range
python3 scripts/messages_to_memory.py --from-date "2025-01-01" --to-date "2025-01-15"

# Search and export as JSON
python3 scripts/search_messages.py --query "invoice" --json

# Create attachment catalog with stats
python3 scripts/catalog_attachments.py

# Verify installation
python3 scripts/verify_installation.py
```

## Troubleshooting Quick Fixes

### "Production database not found"
```bash
# Check if database exists
ls -la ~/Library/Messages/chat.db

# If it doesn't exist, Messages.app may not be configured
```

### "Cannot read database"
1. Go to System Preferences → Security & Privacy → Privacy
2. Click "Full Disk Access"
3. Add and enable Terminal.app

### "Replica is stale"
```bash
# Simply update it
python3 scripts/safe_message_replicator.py
```

### LaunchAgent not working
```bash
# Check logs
tail -f /tmp/imessage-sync.log
tail -f /tmp/imessage-sync.error.log

# Reload
launchctl unload ~/Library/LaunchAgents/com.los.imessage-sync.plist
launchctl load ~/Library/LaunchAgents/com.los.imessage-sync.plist
```

## Safety Reminders

- ✅ All scripts use **read-only** access to production database
- ✅ **Never** writes to `~/Library/Messages/chat.db`
- ✅ **Never** copies the 40GB+ Attachments folder
- ✅ All operations include **integrity verification**
- ✅ **10 snapshots** kept automatically for backup

## File Locations Reference

| What | Where |
|------|-------|
| Production DB | `~/Library/Messages/chat.db` |
| Replica DB | `~/iMessage-Replicas/current/chat.db` |
| Snapshots | `~/iMessage-Replicas/snapshots/` |
| Exported Messages | `~/Messages/sync/` |
| Attachment Catalog | `~/iMessage-Replicas/attachments_catalog.json` |
| Logs | `/tmp/imessage-sync.log` |

## Getting Help

1. **Verify installation:** `python3 scripts/verify_installation.py`
2. **Check documentation:** [Messages/README.md](Messages/README.md)
3. **View logs:** `tail -f /tmp/imessage-sync.log`
4. **Test with stats:** `python3 scripts/safe_message_replicator.py --stats-only`

---

**Total setup time: ~5 minutes**
**Daily usage time: ~30 seconds**

*Built for the Life Operating System (LOS)*
