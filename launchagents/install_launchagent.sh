#!/bin/bash
#
# Install LaunchAgent for iMessage Auto-Sync
#
# This script:
# 1. Copies the plist to ~/Library/LaunchAgents/
# 2. Replaces YOUR_USERNAME with actual username
# 3. Loads the LaunchAgent
# 4. Verifies it's running
#

set -e

echo "======================================================================"
echo "iMessage Auto-Sync LaunchAgent Installer"
echo "======================================================================"
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Get current username
USERNAME=$(whoami)
HOME_DIR="$HOME"

echo "Username: $USERNAME"
echo "Home: $HOME_DIR"
echo "Project: $PROJECT_DIR"
echo ""

# LaunchAgent destination
LAUNCH_AGENTS_DIR="$HOME_DIR/Library/LaunchAgents"
PLIST_NAME="com.los.imessage-sync.plist"
DEST_PLIST="$LAUNCH_AGENTS_DIR/$PLIST_NAME"

# Create LaunchAgents directory if it doesn't exist
mkdir -p "$LAUNCH_AGENTS_DIR"

# Copy and customize plist
echo "Installing LaunchAgent..."
cat "$SCRIPT_DIR/$PLIST_NAME" | \
    sed "s|/Users/YOUR_USERNAME|$HOME_DIR|g" | \
    sed "s|YOUR_USERNAME|$USERNAME|g" > "$DEST_PLIST"

echo "✓ Plist copied to $DEST_PLIST"

# Set correct permissions
chmod 644 "$DEST_PLIST"
echo "✓ Permissions set"

# Unload if already loaded (ignore errors)
launchctl unload "$DEST_PLIST" 2>/dev/null || true

# Load the LaunchAgent
echo ""
echo "Loading LaunchAgent..."
launchctl load "$DEST_PLIST"
echo "✓ LaunchAgent loaded"

# Verify
echo ""
echo "Verifying installation..."
if launchctl list | grep -q "com.los.imessage-sync"; then
    echo "✓ LaunchAgent is running"
else
    echo "⚠ LaunchAgent may not be running. Check logs at:"
    echo "  /tmp/imessage-sync.log"
    echo "  /tmp/imessage-sync.error.log"
fi

echo ""
echo "======================================================================"
echo "Installation Complete!"
echo "======================================================================"
echo ""
echo "The iMessage replicator will now run:"
echo "  • Every hour"
echo "  • At system startup"
echo ""
echo "Logs are available at:"
echo "  Standard: /tmp/imessage-sync.log"
echo "  Errors:   /tmp/imessage-sync.error.log"
echo ""
echo "To manually trigger a sync:"
echo "  python3 $PROJECT_DIR/scripts/safe_message_replicator.py"
echo ""
echo "To uninstall:"
echo "  launchctl unload $DEST_PLIST"
echo "  rm $DEST_PLIST"
echo ""
