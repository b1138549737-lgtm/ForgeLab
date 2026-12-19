# EDA existing-client diagnostic (2026-12-19)

User-observed error: EPERM: operation not permitted, open D:\Documents\LCEDA-Pro\logs\warn\20261219.log.

No editor was started or closed during this diagnostic. No log was removed, modified directly, or copied into the repository. No system ACL, administrator rights, or security setting was changed.

- Default Dot Windows executor is read-only. It could read log metadata but its CIM query was denied. Project writes and the connection probe used individually reviewed normal-user execution outside that read-only executor. This distinction does not imply administrator privileges.
- At the time of the probe there was one top-level EDA process, started at 14:30:45, with three same-session child processes (crashpad, GPU, utility); no second top-level process was observed. This cannot establish historical state at failure time.
- The existing log could be opened in shared read mode (49,065 bytes; 17:31:48). This rules out a complete exclusive deny-read lock at probe time, not a writer conflict or a historical lock.
- Official CLI doctor returned connected=true, versionMatch=true, 4.1.128.eafc08c8. Session list had 18 closed historical entries and no live ForgeLab entry. No historical session was opened, invoked, closed or altered. No active ForgeLab schematic could be verified.
- Immediate failure was on the log open. Dot's normal sandbox cannot perform the required write outside the project; use the existing user-opened editor, not a repeat launch in the sandbox. It is not yet possible to attribute the original failure uniquely to sandbox restrictions versus a transient lock or other outside policy.
- Once a ForgeLab-only schematic is manually open, recheck session list, require its exact project path before invoking any call, then read active document info. No export is considered real until that session and page are confirmed.