#!/usr/bin/env bash
HOOK_DIR=".git/hooks"
mkdir -p "$HOOK_DIR"
cat << 'EOF' > "$HOOK_DIR/pre-push"
#!/usr/bin/env bash
while read local_ref local_sha remote_ref remote_sha
do
    if [[ "$local_ref" == *"entire/checkpoints/v1"* ]]; then
        echo "Error: Refusing to push telemetry branch $local_ref"
        exit 1
    fi
done
exit 0
EOF
chmod +x "$HOOK_DIR/pre-push"
echo "Security hooks installed"
