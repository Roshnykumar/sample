# Discovery Checklist

Complete this for each ingest point family before implementing integrations.

## Ingest point: _________________

### Relay / Kubernetes

- [ ] Namespace: _________________
- [ ] X-side relay pod name or label selector: _________________
- [ ] Y-side relay pod name or label selector: _________________
- [ ] Restart method: `kubectl delete pod` / API / other: _________________
- [ ] Time for pod to become Ready after restart: _____ seconds
- [ ] Who has permission to delete pods: _________________

### Endpoints (from Targon logs or config)

- [ ] Main IP:port: _________________
- [ ] Spare IP:port: _________________
- [ ] Interface IPs: _________________

### Bitrate monitoring

- [ ] Source (Grafana / API / metrics / logs): _________________
- [ ] Query or endpoint for X-side bitrate: _________________
- [ ] Query or endpoint for Y-side bitrate: _________________
- [ ] Threshold for "bitrate OK" (e.g. > 0, > 1 Mbps): _________________

### VIP (VideoIPath)

- [ ] API base URL: _________________
- [ ] Auth method: _________________
- [ ] Source ID in VIP: _________________
- [ ] Destination ID pattern: _________________
- [ ] API call to check path status: _________________
- [ ] API call to check source sending: _________________

### Logs (Targon / TR07)

- [ ] Log system: Loki / CloudWatch / kubectl logs / other: _________________
- [ ] Pod/label selector: _________________
- [ ] Key log patterns:
  - [ ] `"started a connect request for"`
  - [ ] `"Adding device"` / `"updating device"`
  - [ ] Bitrate-related lines: _________________

### Ticket integration (optional)

- [ ] Freshdesk API key available: yes / no
- [ ] Ticket field for ingest point ID: _________________
- [ ] Auto-reply template owner: _________________

## Example: EC-REM690-Y (from ticket #295266)

| Item | Value |
|------|-------|
| Namespace | `automationx2b` (from device label) |
| X relay pod | `in-relay-faf6a057-1091-4106-85b4-a42a5114c05e-f4c7966b7-rx2h7` |
| Y relay pod | `in-relay-f40b1ffb-4027-45b3-9c57-a9ecf55baa00-6556db7778-mpdqj` |
| Endpoints | `100.123.49.150:5004`, `100.123.49.158:5004` |
| VIP source | `EC-REM690-Y` |
| RCA pattern | Connected 20:08, no bitrate; restart 21:35 fixed → VIP likely not sending initially |
