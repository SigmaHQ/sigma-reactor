#!/bin/bash
# Linux lab for reproducing exploits: Sysmon for Linux, auditd, rsigma, Sigma tooling.
# Written for the Claude Code cloud environment (Ubuntu container, root, no systemd),
# where it can be used as setup script of the environment. Run once as root.
# On other systems use it as reference: with systemd, start the services with
# systemctl instead of lab-start.
# No daemons are started here. Run `lab-start` at the beginning of a session.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

# auditd, rsyslog and Sysmon for Linux (Microsoft package repository)
. /etc/os-release
curl -fsSL -o /tmp/ms.deb "https://packages.microsoft.com/config/ubuntu/$VERSION_ID/packages-microsoft-prod.deb"
dpkg -i /tmp/ms.deb
apt-get update -q || true
apt-get install -y -q auditd rsyslog sysmonforlinux

# rsigma, same pinned release as in .github/workflows/tests.yml
RSIGMA=0.31.0
RSIGMA_SHA256=f5bcca611c60134e1e51691674a94207468711eef5e3e0663699086b31c054ad
URL=https://github.com/timescale/rsigma/releases/download/v$RSIGMA/rsigma-x86_64-unknown-linux-gnu.tar.gz
curl -fsSL -o /tmp/rsigma.tgz "$URL"
echo "$RSIGMA_SHA256  /tmp/rsigma.tgz" | sha256sum --check
tar xzf /tmp/rsigma.tgz -C /usr/local/bin ./rsigma

# Sigma validation tools in a virtual environment
python3 -m venv /opt/lab/venv
/opt/lab/venv/bin/pip install -q PyYAML yamllint pysigma sigma-cli 'pySigma-validators-sigmahq==0.21.*'
ln -sf /opt/lab/venv/bin/sigma /opt/lab/venv/bin/yamllint /usr/local/bin/

# Keep more audit log: all execve calls fill the default 5 x 8 MB within minutes
sed -i 's/^max_log_file =.*/max_log_file = 200/; s/^num_logs =.*/num_logs = 10/' /etc/audit/auditd.conf

# Sysmon configuration: log all process, file and network events
cat > /opt/lab/sysmon.xml <<'EOF'
<Sysmon schemaversion="4.81">
  <EventFiltering>
    <ProcessCreate onmatch="exclude"/>
    <FileCreate onmatch="exclude"/>
    <FileDelete onmatch="exclude"/>
    <NetworkConnect onmatch="exclude"/>
  </EventFiltering>
</Sysmon>
EOF

# lab-start: starts logging in a session (the container has no systemd)
cat > /usr/local/bin/lab-start <<'EOF'
#!/bin/bash
# Starts rsyslog, auditd and Sysmon. Safe to run again. Logs:
#   Sysmon: /var/log/syslog (XML)   auditd: /var/log/audit/audit.log
CONFIG=${1:-/opt/lab/sysmon.xml}
pgrep -x rsyslogd >/dev/null || rsyslogd
pgrep -x auditd >/dev/null || auditd
auditctl -l | grep -q 'key=exec' || auditctl -a always,exit -F arch=b64 -S execve,execveat -k exec
mountpoint -q /sys/kernel/tracing || mount -t tracefs tracefs /sys/kernel/tracing
if ! pgrep -x sysmon >/dev/null; then
  sysmon -accepteula -i "$CONFIG" >/dev/null 2>&1   # fails at systemctl, but writes the config
  (cd /opt/sysmon && nohup ./sysmon -i /opt/sysmon/config.xml -service >/var/log/sysmon.out 2>&1 &)
  sleep 5
fi
echo lab-start-selftest > /tmp/.lab-start-selftest; sleep 2
for p in rsyslogd auditd sysmon; do pgrep -x $p >/dev/null && echo "ok   $p" || echo "FAIL $p"; done
grep -q lab-start-selftest /var/log/syslog && echo "ok   Sysmon events" || echo "FAIL Sysmon events"
grep -q 'key="exec"' /var/log/audit/audit.log && echo "ok   auditd events" || echo "FAIL auditd events"
EOF
chmod +x /usr/local/bin/lab-start

rsigma --version && sigma version && sysmon -h 2>&1 | head -3
