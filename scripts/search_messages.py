#!/usr/bin/env python3
"""
iMessage Search Tool

Quick CLI tool for searching messages in the iMessage replica database.

Features:
- Full-text search across all messages
- Filter by contact, date range, sender
- Output as pretty-printed text or JSON
- Uses replica database (read-only)

Examples:
    python search_messages.py --query "deadline" --contact "John"
    python search_messages.py --query "project" --from-date "2025-01-01"
    python search_messages.py --query "meeting" --json
"""

import os
import sys
import sqlite3
import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional


class MessageSearch:
    """Search iMessage database."""

    # Apple epoch starts at 2001-01-01
    APPLE_EPOCH_OFFSET = 978307200

    def __init__(self, replica_db: Optional[str] = None):
        """Initialize with replica database path."""
        home = Path.home()

        # Use replica database (read-only)
        if replica_db:
            self.replica_db = Path(replica_db)
        else:
            self.replica_db = home / "iMessage-Replicas" / "current" / "chat.db"

    def verify_replica(self) -> bool:
        """Verify replica database exists and is accessible."""
        if not self.replica_db.exists():
            print(f"✗ Replica database not found at {self.replica_db}", file=sys.stderr)
            print(f"  Run safe_message_replicator.py first to create a replica.", file=sys.stderr)
            return False

        if not os.access(self.replica_db, os.R_OK):
            print(f"✗ Cannot read replica database at {self.replica_db}", file=sys.stderr)
            return False

        return True

    @staticmethod
    def apple_timestamp_to_datetime(apple_timestamp: Optional[float]) -> Optional[datetime]:
        """Convert Apple timestamp to Python datetime."""
        if apple_timestamp is None:
            return None

        try:
            timestamp_seconds = apple_timestamp / 1_000_000_000
            unix_timestamp = timestamp_seconds + MessageSearch.APPLE_EPOCH_OFFSET
            return datetime.fromtimestamp(unix_timestamp)
        except (ValueError, OSError):
            return None

    @staticmethod
    def format_timestamp(dt: Optional[datetime]) -> str:
        """Format datetime for display."""
        if dt is None:
            return "Unknown"
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    def search_messages(
        self,
        query: str,
        contact_filter: Optional[str] = None,
        from_date: Optional[datetime] = None,
        to_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict]:
        """Search messages with filters."""
        if not self.verify_replica():
            return []

        try:
            conn = sqlite3.connect(f"file:{self.replica_db}?mode=ro", uri=True)
        except Exception as e:
            print(f"✗ Failed to connect to replica: {e}", file=sys.stderr)
            return []

        cursor = conn.cursor()

        # Build query
        sql_query = """
            SELECT
                m.ROWID,
                m.text,
                m.date,
                m.is_from_me,
                h.id as sender_id,
                c.display_name as chat_name,
                c.chat_identifier
            FROM message m
            LEFT JOIN handle h ON m.handle_id = h.ROWID
            LEFT JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
            LEFT JOIN chat c ON cmj.chat_id = c.ROWID
            WHERE m.text LIKE ?
        """

        params = [f"%{query}%"]

        # Add contact filter
        if contact_filter:
            sql_query += " AND (h.id LIKE ? OR c.display_name LIKE ? OR c.chat_identifier LIKE ?)"
            params.extend([f"%{contact_filter}%", f"%{contact_filter}%", f"%{contact_filter}%"])

        # Add date filters
        if from_date:
            apple_ts = (from_date.timestamp() - self.APPLE_EPOCH_OFFSET) * 1_000_000_000
            sql_query += " AND m.date >= ?"
            params.append(apple_ts)

        if to_date:
            apple_ts = (to_date.timestamp() - self.APPLE_EPOCH_OFFSET) * 1_000_000_000
            sql_query += " AND m.date <= ?"
            params.append(apple_ts)

        sql_query += " ORDER BY m.date DESC LIMIT ?"
        params.append(limit)

        cursor.execute(sql_query, params)

        results = []
        for row in cursor.fetchall():
            rowid, text, date, is_from_me, sender_id, chat_name, chat_identifier = row

            if not text:
                continue

            message_dt = self.apple_timestamp_to_datetime(date)

            results.append({
                "rowid": rowid,
                "text": text,
                "date": self.format_timestamp(message_dt),
                "datetime_obj": message_dt,
                "is_from_me": bool(is_from_me),
                "sender": sender_id if not is_from_me else "Me",
                "chat_name": chat_name or chat_identifier or "Unknown",
                "chat_identifier": chat_identifier
            })

        conn.close()
        return results

    def print_results(self, results: List[Dict], show_context: bool = False):
        """Print search results in a nice format."""
        if not results:
            print("\nNo messages found matching your criteria.")
            return

        print(f"\n{'='*80}")
        print(f"Found {len(results)} message(s)")
        print(f"{'='*80}\n")

        for i, msg in enumerate(results, 1):
            print(f"[{i}] {msg['date']} - {msg['sender']} in {msg['chat_name']}")
            print(f"    {msg['text']}")
            print()

    def export_json(self, results: List[Dict]) -> str:
        """Export results as JSON."""
        # Remove datetime objects for JSON serialization
        json_results = []
        for r in results:
            result = r.copy()
            result.pop("datetime_obj", None)
            json_results.append(result)

        return json.dumps({
            "count": len(json_results),
            "results": json_results
        }, indent=2)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Search iMessage database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --query "deadline" --contact "John"
  %(prog)s --query "project" --from-date "2025-01-01"
  %(prog)s --query "meeting" --days 7 --json
        """
    )

    parser.add_argument(
        "--query", "-q",
        required=True,
        help="Search query (case-insensitive)"
    )
    parser.add_argument(
        "--replica-db",
        help="Path to replica database (default: ~/iMessage-Replicas/current/chat.db)"
    )
    parser.add_argument(
        "--contact", "-c",
        help="Filter by contact name or phone/email"
    )
    parser.add_argument(
        "--from-date",
        help="Search from this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--to-date",
        help="Search to this date (YYYY-MM-DD)"
    )
    parser.add_argument(
        "--days",
        type=int,
        help="Search last N days"
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=100,
        help="Maximum number of results (default: 100)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON"
    )
    parser.add_argument(
        "--context",
        action="store_true",
        help="Show additional context for each message"
    )

    args = parser.parse_args()

    # Parse dates
    from_date = None
    to_date = None

    if args.from_date:
        try:
            from_date = datetime.strptime(args.from_date, "%Y-%m-%d")
        except ValueError:
            print(f"✗ Invalid from-date format. Use YYYY-MM-DD", file=sys.stderr)
            sys.exit(1)

    if args.to_date:
        try:
            to_date = datetime.strptime(args.to_date, "%Y-%m-%d")
        except ValueError:
            print(f"✗ Invalid to-date format. Use YYYY-MM-DD", file=sys.stderr)
            sys.exit(1)

    if args.days:
        from datetime import timedelta
        from_date = datetime.now() - timedelta(days=args.days)

    # Create searcher
    searcher = MessageSearch(replica_db=args.replica_db)

    # Search
    results = searcher.search_messages(
        query=args.query,
        contact_filter=args.contact,
        from_date=from_date,
        to_date=to_date,
        limit=args.limit
    )

    # Output
    if args.json:
        print(searcher.export_json(results))
    else:
        searcher.print_results(results, show_context=args.context)

    sys.exit(0)


if __name__ == "__main__":
    main()
