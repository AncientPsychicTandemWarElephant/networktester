#!/bin/bash
# Samba Setup Commands for WinTestLab
# Run these commands as administrator to complete the setup

echo "=== WinTestLab Samba Configuration Setup ==="

# Step 1: Add the required Samba share configurations
echo "Adding Samba share configurations..."
sudo tee -a /etc/samba/smb.conf << 'EOF'

[shared]
   path = /home/nicktrevean/shared
   browseable = yes
   read only = no
   guest ok = yes
   create mask = 0755
   directory mask = 0755
   force user = nicktrevean
   comment = WinTestLab Shared Folder for Logs

[wintestlab_logs]
   path = /home/nicktrevean/shared/wintestlab_logs
   browseable = yes
   read only = no
   guest ok = yes
   create mask = 0755
   directory mask = 0755
   force user = nicktrevean
   comment = WinTestLab Installation and Runtime Logs
EOF

# Step 2: Test the configuration
echo "Testing Samba configuration..."
sudo testparm

# Step 3: Restart Samba services
echo "Restarting Samba services..."
sudo systemctl restart smbd
sudo systemctl restart nmbd

# Step 4: Enable services on boot
echo "Enabling Samba services on boot..."
sudo systemctl enable smbd
sudo systemctl enable nmbd

# Step 5: Check service status
echo "Checking service status..."
sudo systemctl status smbd --no-pager
sudo systemctl status nmbd --no-pager

# Step 6: Show available shares
echo "Available Samba shares:"
smbclient -L localhost -N

echo ""
echo "=== Setup Complete! ==="
echo "The following shares are now available:"
echo "- \\\\<SERVER_IP>\\shared (Main shared folder)"
echo "- \\\\<SERVER_IP>\\wintestlab_logs (Log files only)"
echo ""
echo "Directory structure created at:"
echo "- /home/nicktrevean/shared/wintestlab_logs/installation/"
echo "- /home/nicktrevean/shared/wintestlab_logs/runtime/"  
echo "- /home/nicktrevean/shared/wintestlab_logs/updates/"