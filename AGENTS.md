# Instructions for AI agents

This file tells coding agents how to work in this repository. Read [README.md](README.md) first:
it describes the purpose, the methodology, the repository layout, the AI Generation Rating and
the tests. This file adds the working rules behind it.

The task is usually: take one vulnerability, reproduce its exploitation in a lab, find log
artifacts that are suitable for detection, write Sigma rules for them, prove that the rules
match the recorded logs, and add everything to this repository.

Instructions of the person you work for take precedence over this file.

## Ground rules

- Everything in this repository is in English: rules, ratings, logs, commit messages, issues and pull requests.
- All contents are released under the Detection Rule License (DRL) 1.1, see [LICENSE](LICENSE).
- Exploit only systems that you installed yourself in an isolated lab. Never send exploit traffic to any other system.
- Use harmless payloads that only prove execution, such as `id`, `uname` or a file with a marker.
- Do not add exploit code, PoC scripts or payload generators to this repository.
- The repository is public. Check every file for secrets, personal data and internal host names or addresses before you commit it.
- Do not weaken a test, an expected match count or the validator configuration to get a green run. Fix the rule or the log instead.

## Workflow for a vulnerability

### 1. Prepare the lab

Logging must work before the vulnerable software is installed, and you must have verified that events are written.

- **Linux:** Sysmon for Linux and auditd. [lab/setup-linux.sh](lab/setup-linux.sh) installs them together with rsigma and the Sigma tooling. Run it once as root, then run `lab-start` in every session and continue only when its self-test reports that Sysmon and auditd events are written. The script was written for the Claude Code cloud environment (Ubuntu container, root, no systemd), where it can be used as setup script of the environment. On other systems use it as reference and adapt it, for example start the services with systemd.
- **Windows:** Sysmon and Windows process creation auditing (event 4688 with command line). Collect further logs that fit the product, such as the Application log or IIS logs.
- Enable the logs of the product itself as well: web server access and error logs, application logs.

Notes on the behavior of the Linux lab are in [Lab notes](#lab-notes).

### 2. Reproduce the vulnerability

- Install a vulnerable version of the affected software, for example WordPress for a WordPress vulnerability, and exploit it. Use a public exploit, or derive one from advisories, patches and write-ups.
- **Counter-test:** whenever possible, run the same exploit against a version in which the vulnerability is fixed, and compare the logs of both runs. Artifacts that also appear with the fixed version do not prove a successful exploitation.
- Record benign use of the same feature where this is possible, for example a legitimate login, upload or administrative action. It is the only negative test for Linux, web server and application rules.
- Keep notes on versions, setup and deviations from a real attack. They are needed for the rating.

### 3. If it can't be reproduced

Research how the exploitation looks like, for example in threat intelligence reports about exploit activity, vendor advisories and patches. Always use several sources. Rules that are based on such sources are allowed, the rating must show it. Logs written by hand for these rules get `synthetic` in the file name.

### 4. Look for artifacts

Check the logs for artifacts that are characteristic for the exploitation: process relationships, command line parameters, created or deleted files, requests, application log messages. Prefer artifacts that separate a successful exploitation from an attempt and from normal operation.

If there is no usable artifact, write no rule and record the vulnerability in `no-rules.json`, see [Vulnerabilities without rules](#vulnerabilities-without-rules).

### 5. Check for existing rules

Search the [SigmaHQ rule repository](https://github.com/SigmaHQ/sigma), including its open pull requests, and this repository for rules that already cover the artifact. Do not write a rule that duplicates an existing one. If an existing generic rule covers the activity, say so in the rating or in the `reason` of the `no-rules.json` entry.

### 6. Write the rules

Follow the [Sigma specification](https://github.com/SigmaHQ/sigma-specification) and the SigmaHQ conventions, `sigma check` enforces most of them. In addition:

- `status: experimental`, always.
- `author` contains the note `(AI assisted)`, for example `author: Jane Doe (AI assisted)`. Use the name of the person you work for.
- A new random UUID as `id`. Link rules for the same activity in different log sources with `related`.
- Tags: the matching ATT&CK tactics and techniques, `cve.<year>-<number>` and `detection.emerging-threats`. Use the tactic names of the current ATT&CK version (`attack.stealth` and `attack.defense-impairment` instead of `attack.defense-evasion`).
- File names start with the log source and contain the CVE: `proc_creation_lnx_exploit_cve_2026_12345_<what>.yml`. Prefixes in use: `proc_creation_lnx_`, `proc_creation_win_`, `file_event_lnx_`, `file_delete_lnx_`, `image_load_win_`, `lnx_auditd_`, `web_`, `web_iis_`, `win_application_`, `app_<product>_`, `java_`, `correlation_`.
- Titles: `CVE-2026-12345 Exploitation - <What Is Detected>` if a match proves the exploitation, `Potential CVE-2026-12345 Exploitation - ...` if it does not. A generic rule that is not specific for the vulnerability gets a generic title and no CVE tag.
- No separate rule for attempted exploitation if it would be very similar to the rule for successful exploitation.
- The description says what is detected and why it indicates the exploitation. `falsepositives` names the benign activity that was observed or is expected.
- Only use fields that appeared in the recorded logs. On Linux, do not build rules on `ParentCommandLine`, see [Lab notes](#lab-notes).
- Only Sigma rules may have the extension `.yml` below `rules/`. Other YAML files break the tests.

### 7. Prepare the logs

Convert the logs to JSONL in `logs/`, one JSON object per line, with the field names that the rules use (`Image`, `CommandLine`, `cs-uri-stem`, ...).

- File names: `<source>_<detail>.jsonl`, for example `linux_sysmon_process_creation`, `linux_sysmon_file_event`, `linux_auditd`, `webserver_nginx`, `webserver_apache`, `webserver_iis`, `windows_sysmon_<detail>`, `windows_application_<detail>`, `application_<product>`. Add `_vulnerable`, `_patched` or a version if both runs are included, and `_synthetic` for logs written by hand.
- Include the counter-test and the benign activity, not only the matching events.
- Limit large logs to the relevant users, processes or time frames. Keep all records of an auditd event (same serial) together.
- Remove events of the lab automation and of the agent itself, for example its own shell, tool and configuration paths, and root shells that contain exploit source code.
- Replace the payload with `REDACTED` where a log would otherwise contain a complete exploit for a recently fixed vulnerability, and mention it in the rating. The rules must still match.

### 8. Test the rules

Match every rule against the logs with [rsigma](https://github.com/timescale/rsigma):

```sh
rsigma engine eval -r rule.yml --quiet --no-stats < logs/linux_sysmon_process_creation.jsonl
```

A rule must match the exploitation and must not match the counter-test or the benign activity. If a rule also matches the logs of the fixed version, either improve it or keep it as a `Potential ...` rule and state this in the rating. A rule with significant false positives is not published.

### 9. Write the AI Generation Rating

One `AI-Generation-Rating.md` per vulnerability directory that covers all its rules. The rating is never part of a rule file. The categories and levels are defined in the [README](README.md#ai-generation-rating). Use an existing rating as template, for example the one in `rules/2026/10/CVE-2026-110447`.

- Start with a short paragraph on how the vulnerability was reproduced: software and versions, source of the exploit, what the payload did.
- Then a table with one row per category and one column per rule:

  | | Web server | Process creation |
  |---|---|---|
  | **Confidence** | ●●●● full | ●●●○ high |
  | **Simulation** | ●●●○ high | ●●○○ medium |
  | **Threat intel** | ●○○○ low | ●○○○ low |
  | **Model knowledge** | ○○○○ none | ●○○○ low |

- Levels: `○○○○ none`, `●○○○ low`, `●●○○ medium`, `●●●○ high`, `●●●● full`. Use `full` only if the rule is based completely on that category.
- Confidence is `full` as soon as the rule matched real logs of the reproduced activity. Untested variants go into the notes.
- Below the table, one section per rule with its title, its file name (the tests require it) and the notes as short bullet points: uncertainties, assumptions, untested variants, known gaps.
- Keep the notes short, but leave out nothing relevant. Relevant: "It was expected that only `sh` is spawned". Irrelevant: "The rule was matched against 12345 events and only matched the exploit activity".
- Always note if a rule also matches the logs of the fixed version, or if the counter-test was not possible.
- No references to internal workflows, tools or conversations.

### 10. Add the vulnerability to the repository

Create `rules/<year>/<month>/<vulnerability>/` with the rules, `AI-Generation-Rating.md`, `info.json` and `logs/`, as shown in the [README](README.md#repository-layout).

- `<year>/<month>` is the date on which the vulnerability was added to the source catalog (`dateAdded` in CISA KEV).
- `<vulnerability>` is the CVE ID, with the name of the vulnerability if it has one: `CVE-2026-105519`, `CVE-2026-142748 - NemesIIS`. Join several CVE IDs of one chain with `_`. Without a CVE ID, use the date of the catalog entry and the name of the vulnerable software.
- `info.json`: `name`, `date_added`, `product` (`Vendor / Product`), `sources` and `tests`. Copy the structure from an existing directory. `tests` maps each rule file to its log files and the exact number of expected matches. Every rule needs at least one match, and logs that are not listed must have zero matches.
- Never edit `DIRECTORY.md` by hand. Run `python tests/generate_directory.py`. After a merge conflict, generate it again.
- If the vulnerability has an entry in `no-rules.json`, remove it.

## Vulnerabilities without rules

Every vulnerability that was checked without resulting in a rule gets an entry in `no-rules.json`: `name` (CVE ID, one entry per CVE), `date_validated` (`YYYY-MM-DD`), `product`, `sources` and a short `reason`.

- The reason starts with `Reproduced:` if the vulnerability was reproduced and no usable artifact was found. Say why, for example "exploit is not distinguishable from a normal login in any log".
- It starts with `Not reproduced:` if it was only assessed from its description, for example because it affects an appliance or software that can't be obtained.
- Use exactly `Windows lab analysis pending` for vulnerabilities that wait for an analysis in the Windows lab.
- Update date and reason after a later analysis, then regenerate `DIRECTORY.md`.

## Selecting vulnerabilities

If you are asked to check the source catalog for new entries (the CISA KEV catalog, also available as JSON at `https://raw.githubusercontent.com/cisagov/kev-data/main/known_exploited_vulnerabilities.json`):

- Suitable: software that is freely available and can be installed in the lab, and exploitation that probably leaves artifacts in host, web server or application logs.
- Usually not suitable: appliances, cloud services, software that needs a license which can't be obtained, kernel and memory corruption flaws without a characteristic log artifact, pure denial of service.
- Every checked entry ends either in a vulnerability directory or in `no-rules.json`.

## Tests

All tests must pass before a pull request is opened. CI runs them again, see [.github/workflows/tests.yml](.github/workflows/tests.yml).

```sh
pip install -r tests/requirements.txt
yamllint --strict .
python tests/test_repository.py
python tests/generate_directory.py --check
sigma check --fail-on-error --fail-on-issues --validation-config tests/sigma_cli_conf.yml rules
python tests/test_logs.py CVE-2026-12345      # without argument: all vulnerabilities
```

- `test_logs.py` needs rsigma in the `PATH` or in `$RSIGMA`. Use the version pinned in the workflow, release binaries are on GitHub.
- If `sigma check` can't download the MITRE ATT&CK data in your environment, run it with a temporary copy of the configuration that additionally disables `attacktag` and `sigmahq_tags_techniques_without_tactics`. Do not commit that copy. CI checks the tags.
- Exceptions for a single rule go into `exclusions` in `tests/sigma_cli_conf.yml`, with a comment that gives the reason.
- Windows rules are matched against the evtx-baseline logs in CI and must not match there. A legitimate, explained match can be added to `tests/known-FPs.csv`.
- Correlation rules: the file name starts with `correlation_`, the base rule is in its own file in the same directory.
- While you fix a failure, rerun only the failing test. Run everything once more before you push.

## Publishing

- Start from the current `main`: fetch before you create the branch.
- Small commits with an English message that names the vulnerability, for example `Add Collabora CODE rules for CVE-2026-110447`.
- Publish every change as a pull request against `main`, from a branch. Never push to `main` directly, also not with push access.
- One pull request per vulnerability. Describe briefly how it was reproduced and which rules it adds, the details are in the rating.
- If `main` moved in the meantime, merge or rebase, regenerate `DIRECTORY.md` and push the branch again.
- Check the CI run of the pull request and fix failures right away. Merging is up to the maintainers.
- Don't use absolute links to this repository in files, use relative links.

### Pull requests to SigmaHQ/sigma

Rules are proposed to [SigmaHQ/sigma](https://github.com/SigmaHQ/sigma) only if a maintainer asks for it for a specific vulnerability. Use [pull request 6866](https://github.com/SigmaHQ/sigma/pull/6866) as model:

- Check again for overlapping rules and open pull requests there. Overlaps cost review rounds.
- Add the simulation logs as regression tests for the rules, as described in `regression_data/README.md` of that repository.
- Write a detailed description: methodology including its limitations, and the AI Generation Rating.
- Follow the conventions of that repository for paths, file names and tags. They differ from the ones here.

## Lab notes

Experience from the Linux lab in the Claude Code cloud environment (Ubuntu container without systemd). Most of it applies to Sysmon for Linux and auditd in general:

- Sysmon for Linux writes its events as XML to `/var/log/syslog`, auditd to `/var/log/audit/audit.log`. Both must be converted to JSONL for the tests.
- Sysmon mostly truncates `ParentCommandLine` to the first argument. Don't build rules on it.
- For children that are started from a thread other than the main thread (Python thread pools, Mono, multithreaded daemons) and for CGI children of Apache, Sysmon reports `ParentImage` as `-` and the thread ID as `ParentProcessId`. auditd reports the real parent process ID. `CurrentDirectory` can then be a usable indicator of the origin. Logs named `linux_auditd_process_creation` contain process events assembled from auditd records including the parent.
- Sysmon reports the resolved target of a symlink as `Image`. File creation events have no command line.
- auditd writes arguments with special characters hex encoded and splits one execution into several records (`SYSCALL`, `EXECVE`, `CWD`, `PATH`). A rule can only combine fields of one record.
- Sysmon and auditd on the host also see processes in Docker containers. Users that exist only in the container appear as `-`.
- Web servers often log nothing that separates a successful exploit from a normal request. Check status, size and path before you write a web rule, and compare with the fixed version.
