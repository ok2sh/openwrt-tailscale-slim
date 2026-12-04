# openwrt-tailscale-slim

A signed opkg feed with a slim Tailscale build for OpenWrt routers with 128 MiB of RAM, such as the GL.iNet Mango (GL-MT300N-V2). A GitHub Actions workflow rebuilds it for every upstream release.

On a Mango, stock `tailscaled` used about 70 MB of RAM, more than half the device. This build keeps only what a router needs to join a tailnet, with the CLI built in: one 16 MB binary in a 5 MB package, instead of 74 MB of binaries. It is not packed with UPX, because UPX loads the whole program into RAM.

## Quickstart

On the router, replace `mipsel_24kc` (Mango) with your `opkg print-architecture` if needed (see [arches.txt](arches.txt)):

```sh
wget -O /tmp/tailscale-slim.pub https://ok2sh.github.io/openwrt-tailscale-slim/key-build.pub
opkg-key add /tmp/tailscale-slim.pub
echo "src/gz tailscale_slim https://ok2sh.github.io/openwrt-tailscale-slim/mipsel_24kc" >>/etc/opkg/customfeeds.conf
opkg update
opkg install tailscale
tailscale up
```

An existing install is upgraded in place and keeps its node identity. Turn off unsupported features first, such as `tailscale set --advertise-exit-node=false`. Later releases install with `opkg update && opkg upgrade tailscale tailscaled`.

## Feature matrix

| Available | Not available |
| --- | --- |
| Join a tailnet and be reachable | Exit node (offer or use) |
| Direct connections via NAT traversal, DERP fallback | Subnet routes (advertise or accept) |
| CLI: `up`, `down`, `status`, `ping`, `set` | MagicDNS and DNS configuration |
| Interactive login and auth keys | Tailscale SSH, Taildrop, Serve, Funnel, Drive |
| Kernel TUN with nftables rules | iptables mode, userspace networking |
| Built-in fallback CA roots | Port mapping (UPnP, NAT-PMP, PCP) |
| | Web client, app connectors, peer relay |
| | Tailnet Lock, auto-update, log upload |

The kept features are listed in [features.txt](features.txt). Everything else is removed with `featuretags --min`.

## Settings

`/etc/config/tailscale` accepts `port` (41641), `state_file` (`/etc/tailscale/tailscaled.state`), `fw_mode` (sets `TS_DEBUG_FIREWALL_MODE`) and `no_logs_no_support` (sets `TS_NO_LOGS_NO_SUPPORT=true`).

## Building

`scripts/build.sh <tailscale source> <output dir> <package release>` builds every architecture into `<output dir>/feed`. The workflow signs each index with the usign key in [key-build.pub](key-build.pub). Tailscale is BSD 3-Clause licensed, and its license ships with every release.
