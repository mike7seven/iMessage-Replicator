# iMessage Safe Replication & Search System

**Production-ready system for safely replicating your iMessage database and making it searchable in your Life Operating System.**

[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Platform: macOS](https://img.shields.io/badge/platform-macOS-lightgrey.svg)](https://www.apple.com/macos/)

## 🎯 What This Does

- **Safely replicates** your 356MB iMessage database with integrity verification
- **Never touches** your 40.7GB attachments folder
- **Exports conversations** to markdown for searchability
- **Provides powerful search** across all your messages
- **Auto-syncs hourly** in the background
- **Integrates with** Life Operating System (LOS) Basic Memory

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd ~/
git clone <your-repo-url> iMessage-Replicator
cd iMessage-Replicator
```

### 2. Create First Replica

```bash
python3 scripts/safe_message_replicator.py
```

This creates a safe, verified copy of your iMessage database.

### 3. Enable Auto-Sync (Optional)

```bash
cd launchagents
./install_launchagent.sh
```

Now your replica automatically updates every hour.

### 4. Export & Search

```bash
# Export last 7 days to markdown
python3 scripts/messages_to_memory.py

# Search your messages
python3 scripts/search_messages.py --query "deadline"

# Create attachment catalog
python3 scripts/catalog_attachments.py
```

## 📁 Project Structure

```
iMessage-Replicator/
├── scripts/
│   ├── safe_message_replicator.py   # Core replication with integrity checks
│   ├── messages_to_memory.py        # Export to markdown for LOS
│   ├── catalog_attachments.py       # Create attachment metadata catalog
│   └── search_messages.py           # CLI search tool
├── launchagents/
│   ├── com.los.imessage-sync.plist  # LaunchAgent configuration
│   └── install_launchagent.sh       # Installation script
├── .claude/
│   └── commands/
│       └── messages-sync.md         # Claude slash command
├── Messages/
│   └── README.md                    # Complete documentation
└── README.md                        # This file
```

## 📚 Documentation

**Full documentation:** [Messages/README.md](Messages/README.md)

Quick links:
- [Quick Start Guide](Messages/README.md#-quick-start)
- [Search Messages](Messages/README.md#4-search-messages)
- [Export to Basic Memory](Messages/README.md#3-export-messages-to-basic-memory)
- [Troubleshooting](Messages/README.md#-troubleshooting)
- [Safety Features](Messages/README.md#-safety-features)

## 🔒 Safety Guarantees

✅ **Read-only access** to production database
✅ **Integrity verification** after every copy
✅ **Never modifies** original iMessage database
✅ **Never copies** the 40GB+ attachments folder
✅ **10 timestamped snapshots** for backup history
✅ **All local processing** - no network connections

## 🛠️ Requirements

- **macOS** (requires Messages.app)
- **Python 3.7+** (uses only standard library)
- **~500MB disk space** for replicas and snapshots
- **Full Disk Access** (for reading Messages database)

No external dependencies required - uses only Python standard library!

## 📊 What You Get

### Database Replication
```bash
$ python3 scripts/safe_message_replicator.py

============================================================
DATABASE STATISTICS
============================================================
Database Size:    356.42 MB
Messages:         45,231
Contacts:         342
Conversations:    287
Attachments:      8,934
============================================================
```

### Message Export
```markdown
# Messages with John Doe

**Period:** 2025-01-12 09:23:14 to 2025-01-19 16:42:08
**Message Count:** 47

---

**2025-01-12 09:23:14** - Me:
> Hey, are we still meeting at 2pm?

**2025-01-12 09:25:32** - +15551234567:
> Yes! See you then.
```

### Powerful Search
```bash
$ python3 scripts/search_messages.py --query "deadline" --contact "Sarah"

Found 12 message(s)
================================================================================

[1] 2025-01-18 14:32:15 - Sarah in Work Team
    Don't forget the deadline is tomorrow!

[2] 2025-01-15 09:12:43 - Me in Work Team
    What's the deadline for the report?
```

### Attachment Catalog
```json
{
  "summary": {
    "total_attachments": 8934,
    "total_size_gb": 40.7,
    "top_mime_types": [
      {"type": "image/jpeg", "count": 4523},
      {"type": "image/png", "count": 2341}
    ]
  }
}
```

## 🎮 Usage Examples

### Basic Operations

```bash
# Create/update replica
python3 scripts/safe_message_replicator.py

# Export last 7 days
python3 scripts/messages_to_memory.py

# Search for keyword
python3 scripts/search_messages.py --query "meeting"

# Create attachment catalog
python3 scripts/catalog_attachments.py
```

### Advanced Options

```bash
# Export specific contact, last 30 days
python3 scripts/messages_to_memory.py --contact "John Doe" --days 30

# Search with date filter
python3 scripts/search_messages.py --query "project" --from-date "2025-01-01"

# Export custom date range
python3 scripts/messages_to_memory.py --from-date "2025-01-01" --to-date "2025-01-15"

# Search as JSON
python3 scripts/search_messages.py --query "invoice" --json
```

### Claude Integration

Within Claude Code:

```
/messages-sync
```

Interactive prompts guide you through sync options.

## 🔧 Installation Details

### LaunchAgent Setup

The LaunchAgent runs automatically:
- **Every hour** to keep replica current
- **At startup** to ensure first sync
- **Logs to** `/tmp/imessage-sync.log`

Install:
```bash
cd launchagents
./install_launchagent.sh
```

Verify:
```bash
launchctl list | grep imessage-sync
```

Uninstall:
```bash
launchctl unload ~/Library/LaunchAgents/com.los.imessage-sync.plist
rm ~/Library/LaunchAgents/com.los.imessage-sync.plist
```

## 📈 Performance

- **Initial replica creation:** ~1 second (356MB copy)
- **Integrity verification:** ~2 seconds
- **Snapshot creation:** ~1 second
- **Message export (7 days):** ~5-10 seconds
- **Search query:** <1 second

All operations are optimized for speed while maintaining safety.

## 🐛 Troubleshooting

### Database Not Found
```bash
# Verify Messages.app is configured
ls -la ~/Library/Messages/chat.db
```

### Permission Denied
- Grant Full Disk Access in System Preferences → Security & Privacy
- Required for accessing Messages database

### LaunchAgent Not Running
```bash
# Check logs
tail -f /tmp/imessage-sync.log
tail -f /tmp/imessage-sync.error.log

# Reload
launchctl unload ~/Library/LaunchAgents/com.los.imessage-sync.plist
launchctl load ~/Library/LaunchAgents/com.los.imessage-sync.plist
```

See [full troubleshooting guide](Messages/README.md#-troubleshooting) for more.

## 📦 What's Included

### Core Scripts

| Script | Purpose | Safety Level |
|--------|---------|--------------|
| `safe_message_replicator.py` | Database replication with integrity checks | 🔒 Read-only |
| `messages_to_memory.py` | Export conversations to markdown | 🔒 Read-only |
| `catalog_attachments.py` | Create attachment metadata catalog | 🔒 Read-only |
| `search_messages.py` | Full-text message search | 🔒 Read-only |

### Automation

- `com.los.imessage-sync.plist` - LaunchAgent configuration
- `install_launchagent.sh` - One-command installation

### Integration

- `.claude/commands/messages-sync.md` - Claude Code slash command
- Markdown export format compatible with Basic Memory

## 🎓 Best Practices

1. **Run first sync manually** to verify setup
2. **Enable LaunchAgent** for automatic updates
3. **Export selectively** using date ranges and contact filters
4. **Check logs periodically** after initial setup
5. **Use search before export** to find exactly what you need
6. **Keep the 10 snapshots** - they're your backup history

## 🔐 Privacy & Security

- ✅ All processing is **100% local**
- ✅ **No network connections** - pure SQLite operations
- ✅ **Read-only access** to production database
- ✅ No third-party dependencies
- ✅ No data leaves your machine
- ✅ Markdown exports are plain text (easy to encrypt if needed)

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

Built for the **Life Operating System (LOS)** project.

Designed with safety, simplicity, and searchability in mind.

---

## Quick Reference

```bash
# Setup
python3 scripts/safe_message_replicator.py        # First sync
./launchagents/install_launchagent.sh             # Enable auto-sync

# Export
python3 scripts/messages_to_memory.py             # Last 7 days
python3 scripts/messages_to_memory.py --days 30   # Last 30 days
python3 scripts/messages_to_memory.py --contact "Name"  # Specific contact

# Search
python3 scripts/search_messages.py --query "text"            # Basic search
python3 scripts/search_messages.py --query "text" --days 7   # Recent only
python3 scripts/search_messages.py --query "text" --json     # JSON output

# Catalog
python3 scripts/catalog_attachments.py            # Create catalog

# Claude
/messages-sync                                    # Interactive sync
```

**Full Documentation:** [Messages/README.md](Messages/README.md)
