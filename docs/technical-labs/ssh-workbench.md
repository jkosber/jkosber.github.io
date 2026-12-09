---
title: SSH Workbench
description: A keyboard-driven terminal app for machines reached over SSH. Pick a machine, connect through OpenSSH, see whether it is reachable and set up key login.
kind: Personal software project
status: Version 0.4.3
tools: [Python 3.14, Textual, OpenSSH, GitHub Actions]
summary:
  role: "Defined what Workbench does, planned each release as small tested tasks and tested it on personal machines."
  built_with: ["Python 3.14", "Textual", "OpenSSH", "uv", "pytest", "Ruff", "GitHub Actions"]
  result: "Shipped version 0.4.3, which hands connections to the system OpenSSH client, never logs in for status checks, never handles a credential, and is covered by 2,119 automated tests run on Windows and Ubuntu."
  source: {label: "GitHub repository", url: "https://github.com/jkosber/ssh-workbench"}
updated: "December 9, 2026"
screenshot:
  src: assets/evidence/ssh-workbench/workbench-main-2026-11-23.webp
  width: 900
  height: 398
  alt: "SSH Workbench in Windows Terminal. The header counts 5 machines: 1 can't check, 1 offline and 3 online. Under a label row reading 'machines' and '2/5', the list shows Web server, Lab box, Storage NAS, Build runner and Garage Pi, each with a status symbol on the left and its alias or address on the right, with Lab box selected. The details for Lab box show its ID in the label row, then status online at 192.0.2.20, a direct connection as admin on port 2222, a key file, two addresses and two links, Dashboard and Docs. The footer lists connect, link, add, edit, delete, key, check, keys and quit."
  caption: "The screen since version 0.4.0, in Windows Terminal at 110×22 on November 23, 2026, with fictional machines and statuses from a stand-in checker"
---

# SSH Workbench

SSH Workbench is a terminal app that keeps a set of machines in one list, each with its way to connect and its web dashboards. Pressing C on a machine hands the terminal to the system's own OpenSSH client. When the session ends, the list comes back with the same machine selected.

It also shows whether each machine's SSH port is answering and walks through setting up key-based login. It runs on Windows 11 and Linux, and I've tested it against the homelab's Proxmox host, a Linux Mint laptop and two Windows PCs.

## Why I wanted it {#why-i-wanted-it}

I wanted one place to see each machine, how to reach it and its web dashboards, and to connect without retyping SSH options. The tool shouldn't replace OpenSSH or store passwords: authentication, keys and host-key checks stay with the SSH client already in use.

## What it does

| Key | What happens |
|---|---|
| C | Workbench suspends itself and runs `ssh` in the same terminal. Typing `exit` brings the list back. |
| R | Checks every machine's SSH port again. Checks also run at startup and every 30 seconds. |
| O | Opens one of the machine's web links, such as a Proxmox dashboard, in the default browser. |
| A, E | Adds or edits a machine in a form that checks each field before saving. |
| X | Deletes the selected machine after asking. |
| K | Sets up key login: pick or create a key, install it on the machine, then test a key-only login. |
| ? | Shows every keyboard shortcut in a panel beside the list and the details. |

The header counts machines by status, most urgent first, and every status keeps its symbol and word, so nothing depends on color. Version 0.4.0 redrew the screen: each pane sits under a label row instead of inside a border, one line shows the result of the last action, and forms and pickers size themselves to their content. The layout follows the terminal's size from 40 columns up. Under 60 columns the list sits above the details, from 100 each row shows the machine's alias or address, and from 130 the list has a column for the SSH user.

A machine is either an alias from the SSH config or a direct entry with addresses, user, port and key. A direct machine can also be exported as an SSH alias, so `ssh <id>` works in any terminal and in scripts.

## Design decisions

<div class="narrative-list" markdown>

OpenSSH does the connecting
: **Decision.** Workbench checks every machine value against the same rules as its config file, then runs the system `ssh` with an argument list, no shell, and `--` before the destination.
: **Why.** No value from the machine file can turn into an SSH option or a shell command. Passwords, keys, the SSH agent and host-key prompts stay with OpenSSH.

Status checks never log in
: **Decision.** A check opens a TCP connection to the SSH port and closes it without sending anything. For status, aliases are resolved with <code>ssh&nbsp;-G</code> only at startup and on R. Since 0.4.3, a command in the SSH config that hangs is ended when <code>ssh&nbsp;-G</code> times out after 10 seconds.
: **Why.** A check every 30 seconds should not add login attempts to a server's auth log. <code>ssh&nbsp;-G</code> can run commands from the SSH config, so it never runs on a timer.

Saves never leave a half-written file
: **Decision.** Each save replaces the file in one step and keeps the version before it as a `.bak` copy. If another program changed the file since it was loaded, Workbench reloads instead of overwriting. Since 0.4.3, saving a machine file that is a symbolic link writes the file the link points to and leaves the link in place.
: **Why.** The machine file may be edited by hand, kept in a synced folder or be a link to a file in one.

Key setup never sees a secret
: **Decision.** K reads only `.pub` files and runs two fixed commands on the machine, in the terminal it hands to SSH.
: **Why.** SSH and `ssh-keygen` ask for passwords and passphrases themselves, so Workbench never handles a credential.

</div>

## How I worked {#how-i-worked}

I developed SSH Workbench with AI coding agents in a test-first workflow, setting each task's goal and acceptance criteria, approving every pull request and release, and testing the app on my own machines.

- One task per pull request, with written acceptance criteria in the roadmap.
- Tests first: each fix starts as a failing test.
- Every pull request, and every push to `main` or a version tag, runs Ruff, the full test suite, a package build and an installed-package check, on Windows and Ubuntu.
- Real-machine checks use my own machines, and test keys are removed afterwards.
- Before a release, the built package is installed as a separate tool, apart from the copy in daily use, and taken through a fixed sequence of key presses in a real terminal. A coding agent drives that run, and since 0.4.1 its screenshots are compared with the previous release's.

I tested the terminal handoff in Windows Terminal and, on October 30, had it checked in Ghostty on Linux. I run the released version as an installed tool.

## Testing

The automated tests use fictional machines and a fake status checker. They never touch a real SSH config, key or network.

Around the 0.2.0 release, checks on my own machines covered the parts tests can't:

- On the Linux Mint laptop, and as administrator on both Windows PCs, Workbench installed a new key and a key-only login worked.
- Key setup on the Proxmox host, where the key file lives behind a cluster-filesystem link.
- A first connection that asked to trust a new host key. The fingerprint was compared before accepting.

Real use then turned up five key-setup problems, fixed in 0.2.1. For example, a commented-out copy of a key counted as installed, and PowerShell progress output leaked into the result on Windows.

Version 0.2.2 fixed three problems that reviews of earlier versions had set aside:

- Pressing Ctrl+C during key setup could still report "Key login works." and save the key. Now no later step runs after Ctrl+C.
- An RSA key too large for the Windows install command failed only after the password prompt. It is now refused before Workbench connects.
- A machine whose status check took over 30 seconds never left Checking, because each timer round replaced the check still running.

Each fix started as a failing test, and the Ctrl+C handling was also checked in Windows Terminal. The same release moved development and CI to Python 3.14.8 and uv 0.13.4 for their security fixes.

Checks of the 0.3.0 layout in Windows Terminal covered sizes from 47×16, the narrowest it allows, up to 199×46, including a resize with the edit form open. Before it replaced my installed copy, the release build went through a separate install and checks at 80×24, 50×24, 120×30 and 80×18, and it quit cleanly.

Versions 0.3.1 to 0.3.3, released October 23 and 24, fixed status and key-setup problems:

- Saving a machine while aliases were still being checked threw those checks away, and a `Match exec` command in the SSH config could draw over Workbench's screen. Version 0.3.1 fixed both, and a side-by-side comparison with 0.3.0 in Windows Terminal, using a fictional SSH config, checked each fix.
- K could open an empty key list, and it silently left out keys the SSH config offers that have no valid `.pub` file. Since 0.3.2 it says when there is no key to offer and names those keys in a "Not listed" line under the list.
- An install error on a Windows machine printed as a block of PowerShell's CLIXML. Version 0.3.2 prints it as plain text. Version 0.3.3 keeps it on one line and, for an administrator account, says the key is installed only once the key file's permissions are set.

For 0.3.2, a new script ran the POSIX key install command in bash, dash, zsh, fish and tcsh on a Linux Mint 22.3 machine, and all five passed. In 0.3.2 and 0.3.3, key setup against a Windows machine with an administrator account ended in a working key login. The 0.3.1, 0.3.2 and 0.3.3 release builds each went through the same four-size check in Windows Terminal.

On October 30 the terminal checks ran on a Linux desktop for the first time: Ghostty 1.4.0 on Arch Linux under Wayland, with the repository's fixture scripts in place of real SSH and key commands. They covered the layout at 56, 59 and 111 columns and at 19 rows, the terminal handoff, key setup and quitting to a working shell. A machine's link opened example.com in the default browser. The run also caught a bug in the terminal fixture: on Linux it started its stand-in SSH under the system Python instead of the project's environment, so every connection failed until the fixture was fixed. The full suite, 1,124 tests by then, passed there with PowerShell 7 available for the Windows-script tests.

Version 0.3.4, released October 31, fixed two problems. Letter keys now work with Caps Lock on or typed as capitals, each doing what its lowercase key does, and a newly selected machine shows its details from the top in its first frame, where before they could appear scrolled down as the previous machine's were. The release build passed the four-size check in Ghostty on Arch Linux, and in Windows Terminal, with Caps Lock on, C handed the terminal to the fixture's stand-in SSH and Q quit. Since this release the manual terminal checks cover Ghostty on Linux as well as Windows Terminal, and the terminal check script runs on Linux.

Version 0.4.0, released November 23, brought the new screen and fixed fifteen problems, most of them crashes and unsafe file paths in machine files, SSH config reading, exports, key setup and opening links. The first full run of its release check, in Ghostty at seven sizes from 40×16 to 160×50, showed a machine's port number split across two rows of the details. That was fixed, starting from a failing test, and in the second full run the port wrapped whole onto the next row. The new look was also checked in Windows Terminal that day, at 80×24, 60×20, 120×30 and 110×22, on the build from before that fix. Version 0.4.1 followed a day later with one fix: on a small terminal, an error message that appeared after the form had scrolled could leave the field in use one row out of view.

In December the project's written rules were audited: every rule a test can check became a test, each past fix got a property test and each module its invariant tests. Those tests found sixteen bugs, fixed in 0.4.2 on December 8. Among them:

- Key paths and SSH config lines that Workbench read differently from OpenSSH or from the system. A carriage return inside a config line, for example, ended the line for Workbench and not for OpenSSH.
- Key presses made right before Enter or Ctrl+S, which Enter or the save did not yet see when they all arrived together.
- Four cases where a machine file that earlier versions loaded is now refused, such as a key path that starts with `-`. The changelog names each one.

Version 0.4.3, released December 9, fixed eleven more: six in keyboard handling, in the machine form, the two confirmation prompts and the SSH key picker, and five in saves, <code>ssh&nbsp;-G</code> and the file that records which aliases the SSH config had. A save keeps the previous backup until the new file is in place. A `Match exec` command that hangs is now ended when <code>ssh&nbsp;-G</code> times out, through a process group on Linux and a Job object on Windows. The keyboard fixes were checked in Ghostty and in Windows Terminal, with a fixture script standing in for the SSH key commands, and the save fixes in Ghostty.

The suite grew from 1,141 tests at 0.3.4 to 2,119, and since December 8 CI runs it with four workers, which took the Windows job from 889 seconds to 342. On the 0.4.3 tag, 2,118 tests passed and 1 was skipped on Ubuntu, and 2,115 passed and 4 were skipped on Windows.

## Limits

- macOS is untested.
- On a Linux desktop, Workbench has been checked in one terminal, Ghostty on Arch Linux, with fixture scripts and no real SSH connection.
- The 0.4 checks in a real terminal used fictional machines and simulated key presses, with no real SSH connection. The release checks never pressed C, K or O; those keys were checked with fixture scripts on the pull requests that changed them.
- Versions 0.4.2 and 0.4.3 are tags without a GitHub release page.
- Saving rewrites the machine file in Workbench's own format, so comments and hand formatting are dropped. It asks before the first such save.
- The Caps Lock fix was checked with simulated key presses, not a physical Caps Lock key.

## Sources

The repository has been public under the MIT license since October 24, 2026. This page draws on these files on `main` as of December 9, 2026, and on my project notes:

- [README](https://github.com/jkosber/ssh-workbench/blob/main/README.md): features, platform support and install
- [User guide](https://github.com/jkosber/ssh-workbench/blob/main/docs/guide.md): the machine file, every feature and troubleshooting
- [Architecture notes](https://github.com/jkosber/ssh-workbench/blob/main/docs/architecture.md): how the code is organized and why
- [Changelog](https://github.com/jkosber/ssh-workbench/blob/main/CHANGELOG.md): what changed in each release
- [Version 0.4.3](https://github.com/jkosber/ssh-workbench/tree/v0.4.3): the tagged source that the README's install command points to
- [Roadmap](https://github.com/jkosber/ssh-workbench/blob/main/docs/roadmap.md): each finished task with its pull request, and the open backlog
- [Validation log](https://github.com/jkosber/ssh-workbench/blob/main/docs/validation.md): checks in real terminals and on real machines, including the Linux desktop checks
- [Testing guide](https://github.com/jkosber/ssh-workbench/blob/main/docs/testing.md): the automated checks and the manual terminal checks
- [CI runs](https://github.com/jkosber/ssh-workbench/actions): Ruff, tests, package build and installed-package check on Windows and Ubuntu

[All projects](index.md) · [Proxmox homelab](proxmox-virtualization.md)
