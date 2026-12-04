# openwrt-tailscale-slim

This repository builds a small Tailscale package for OpenWrt routers with little RAM, and it publishes the packages as a signed opkg feed. A GitHub Actions workflow checks for a new upstream Tailscale release every six hours, builds it, and updates the feed.

## What is in the build

The packages are built from upstream Tailscale source with `featuretags --min`, which removes every optional feature except the ones listed in [features.txt](features.txt):

| Feature | Purpose |
| --- | --- |
| `osrouter` | Sets up the TUN device, addresses and routes on the router. |
| `nattraversal` | Makes direct connections to peers through NAT, with relay fallback. |
| `cli` | Builds the `tailscale` CLI into the `tailscaled` binary. |
| `ipnbus` | Lets `tailscale up` follow the login flow. |
| `bakedroots` | Embeds fallback CA roots, so the router can reach the control server even with an old CA bundle. |

Exit nodes, subnet routes, MagicDNS, Tailscale SSH, Taildrop, Serve, the web client, iptables support, port mapping, auto-update and log uploading are all left out. The router still joins the tailnet and can be reached from other devices over Tailscale. Firewall rules use nftables. The binary is not packed with UPX, because UPX would load the whole program into RAM.

## Packages

The feed provides two packages for each architecture in [arches.txt](arches.txt):

- `tailscaled` contains the binary, `/etc/init.d/tailscale` and `/etc/config/tailscale`.
- `tailscale` is a symlink to `tailscaled`, which runs as the CLI.

The package names match the OpenWrt 22.03 packages, so the feed upgrades an existing install in place.

## Install

Run these commands on the router, and replace `mipsel_24kc` with the architecture from `opkg print-architecture`:

```sh
wget -O /tmp/key https://ok2sh.github.io/openwrt-tailscale-slim/key-build.pub
opkg-key add /tmp/key
echo "src/gz tailscale_slim https://ok2sh.github.io/openwrt-tailscale-slim/mipsel_24kc" >>/etc/opkg/customfeeds.conf
opkg update
opkg install tailscale
tailscale up
```

Before you switch an existing install, turn off any feature that this build leaves out, for example with `tailscale set --advertise-exit-node=false`.

## Settings

The service reads these options from `/etc/config/tailscale`:

| Option | Default | Meaning |
| --- | --- | --- |
| `port` | `41641` | UDP port for peer traffic |
| `state_file` | `/etc/tailscale/tailscaled.state` | Node state and keys |
| `fw_mode` | empty | Sets `TS_DEBUG_FIREWALL_MODE` when it is not empty |
| `no_logs_no_support` | `0` | Sets `TS_NO_LOGS_NO_SUPPORT=true` when it is `1` |

## Building locally

`scripts/build.sh <tailscale source> <output dir> <package release>` builds every architecture and writes the feed to `<output dir>/feed`. It uses the Go toolchain that Tailscale pins in `tool/go`.

The workflow signs each `Packages` index with the usign key whose public half is [key-build.pub](key-build.pub). The secret key is stored in the `USIGN_SECRET_KEY` Actions secret.

Tailscale is licensed under the BSD 3-Clause License, and its license is published with every release and in the feed.
