<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo-light.png" alt="Sigma Reactor" width="520">
  </picture>
</h1>

<p align="center"><strong>Exploit in. Tested Sigma rules out.</strong></p>

<p align="center">
  <a href="DIRECTORY.md">Covered vulnerabilities</a> ·
  <a href="#methodology">How it works</a> ·
  <a href="#validation">Validation</a> ·
  <a href="#contributing">Contributing</a> ·
  <a href="#feedback">Feedback</a> ·
  <a href="#support">Support</a>
</p>

Sigma Reactor is a fast breeder for [Sigma](https://sigmahq.io) rules. It is
built to turn news of a vulnerability into tested detection coverage quickly,
whether that news is a catalog entry, a vendor advisory, a blog post or a tweet.

An AI agent installs the vulnerable software in a lab, exploits it, records the
logs and writes rules for what it finds. Where possible, the patched version is
tested as well.

If a vulnerability can't be fully reproduced, the rules are based on threat
intelligence or model knowledge instead. The [AI Generation Rating](#ai-generation-rating)
of each rule shows its basis, assumptions and known gaps.

Every rule must match at least one log published next to it. This repository
contains the rules, logs, ratings and tests. [DIRECTORY.md](DIRECTORY.md) lists
all covered vulnerabilities, and those that did not result in a rule.

> [!WARNING]
> Speed comes first. All rules are `experimental` and get a shortened, AI-based
> review instead of the strict human review of SigmaHQ. They were tested against
> lab logs with little benign activity, so expect **false positives**. Test them
> in your own environment before you use them for alerting.

## At a glance

<p align="center">
  <img src="assets/infographic.webp" alt="Infographic about Sigma Reactor: why it exists next to the SigmaHQ main repository, the steps an AI agent follows with the instructions in AGENTS.md, from research to tested and rated rules, what the repository contains, and how to create, use and share rules." width="800">
</p>

## Methodology

1. **Selection.** New entries of the source catalog are checked for vulnerabilities that can probably be reproduced in a lab and leave artifacts in host or application logs.
2. **Reproduction.** The vulnerable software is installed in a lab with logging enabled, and the vulnerability is exploited there. Depending on the case, this uses a public exploit or one derived from advisories and patches. Where possible, a patched version and benign activity are recorded as well.
3. **Rule generation.** The logs are searched for artifacts that are characteristic for the exploitation, such as process relationships, command lines, created files or requests. Sigma rules are written for them if SigmaHQ has no matching rule yet.
4. **Fallback.** If a vulnerability can't be reproduced, or only partly, the rules are based on threat intelligence, such as exploitation reports, or on model knowledge. The rating of each rule shows how much of it comes from which basis.
5. **Validation.** The rules are tested as described [below](#validation) and then published. Selected rules are proposed to the [SigmaHQ rule repository](https://github.com/SigmaHQ/sigma) later as pull requests.

Vulnerabilities without a usable log artifact get no rule. They are listed with the reason in the second table
of [DIRECTORY.md](DIRECTORY.md), which is generated from `no-rules.json`.

The process runs automatically for Linux software. Reproductions on Windows are currently started manually.

## Source

Vulnerabilities are currently taken only from the [CISA Known Exploited Vulnerabilities (KEV) catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog). Contributions from other sources are [welcome](#contributing).

## Repository layout

```
rules/<year>/<month>/<vulnerability>/
├── *.yml                      Sigma rules
├── AI-Generation-Rating.md    basis, assumptions and gaps of the rules
├── info.json                  metadata for DIRECTORY.md and expected test results
└── logs/*.jsonl               logs of the simulation, one JSON object per line
```

Year and month are those of the addition to the source catalog.

### Logs

The logs contain exploitation and, where recorded, benign activity from the lab. They were converted to JSON with the field names that the rules use, for example `cs-uri-stem` for web server logs or `Image` for process creation events. Keep the following in mind when you use them:

- Large logs are limited to the relevant users, processes or time frames, and events of the lab automation were removed.
- Exploit payloads are replaced with `REDACTED` where a log would otherwise contain a complete payload for a vulnerability that was fixed only recently.
- Files with `synthetic` in the name were written by hand, because the exploit was not run. The rating names other artificial events.
- Files named `linux_auditd_process_creation` contain process creation events that were assembled from the auditd records of an execution, including the parent process.

## AI Generation Rating

Each vulnerability has an `AI-Generation-Rating.md` that describes on which basis its rules were created. Every rule is rated in four categories from `none` over `low`, `medium` and `high` to `full`:

| Category | Meaning |
|---|---|
| **Confidence** | How sure the model is that the rule works. `full`: tested against real logs of the reproduced activity. `high`: based on threat intelligence that contains log examples or a precise technical description. `medium`: events were derived from technical details in threat intelligence and assumptions were necessary, which can cause inaccuracies. |
| **Simulation** | How much of the rule is based on logs from a simulated exploitation. `full`: the rule is based completely on such logs. |
| **Threat intel** | How much of the rule is based on threat intelligence. |
| **Model knowledge** | How much of the rule is based on knowledge of the AI model that is not backed by logs or threat intelligence. |

`full` confidence does not mean that a rule is free of false positives or covers every variant of an exploit. The notes below the table list uncertainties, assumptions, untested variants and known gaps of each rule.

## Validation

The following tests run for every change:

| Test | Description |
|---|---|
| **Rule validation** | `sigma check` with all pySigma validators including the extended [SigmaHQ validators](https://github.com/SigmaHQ/pySigma-validators-sigmaHQ), in the same configuration as the SigmaHQ repository, plus YAML linting and checks of the repository conventions. |
| **Positive tests** | Every rule is matched with [rsigma](https://github.com/timescale/rsigma) against all logs of its vulnerability. The number of matches must be exactly the one given in `info.json`. |
| **Negative tests** | The rules are matched against the Windows logs of the [evtx-baseline](https://github.com/NextronSystems/evtx-baseline) project and must not match, as in the SigmaHQ repository. |

The baseline contains only Windows event logs. **Rules for Linux, web server and application logs therefore have no negative test** apart from the benign events in the simulation logs.

To run the tests locally, install rsigma and then:

```sh
pip install -r tests/requirements.txt
python tests/test_repository.py
sigma check --fail-on-error --fail-on-issues --validation-config tests/sigma_cli_conf.yml rules
python tests/test_logs.py                     # or: python tests/test_logs.py CVE-2026-61500
python tests/generate_directory.py            # updates DIRECTORY.md
```

## Tools, infrastructure and models

| | |
|---|---|
| **AI models** | Anthropic Claude. The rules published so far were generated mainly with Claude Mythos 5.2. This repository and its tests were built with Claude Opus 5.6. |
| **AI environment** | [Claude Code](https://claude.com/claude-code) |
| **Linux lab** | Claude cloud environment (Ubuntu container), with vulnerable software installed directly or in Docker |
| **Windows lab** | Own Windows 11 virtual machine |
| **Linux logging** | [Sysmon for Linux](https://github.com/microsoft/SysmonForLinux), auditd, web server and application logs |
| **Windows logging** | [Sysmon](https://learn.microsoft.com/sysinternals/downloads/sysmon), Windows process creation auditing, event logs, IIS logs |
| **Rule tests** | [rsigma](https://github.com/timescale/rsigma), [Sigma CLI](https://github.com/SigmaHQ/sigma-cli) with [pySigma](https://github.com/SigmaHQ/pySigma), [evtx-baseline](https://github.com/NextronSystems/evtx-baseline) |

## Contributing

Everyone can contribute rules with a pull request. Sources other than the CISA KEV catalog are welcome, and so are products that are not covered yet.

Please use the instructions for AI agents in [AGENTS.md](AGENTS.md). They describe the whole process, from the lab to the pull request. Claude Code reads them automatically. [lab/setup-linux.sh](lab/setup-linux.sh) installs the logging and test tools for a Linux lab.

### Where help is needed most

The agent behind this repository currently covers only open source and other freely available software. If you have a lab with products such as Citrix or Microsoft Exchange that can be used for this purpose, that would be a huge win. You can run your own agent there or offer access to the lab, see [Support](#support).

### Coordination

It makes little sense if several agents cover the same source and the same products. Before you let an agent work autonomously, please suggest in a [discussion](../../discussions) or an [issue](../../issues) which source and products it should cover.

### Pull requests

Please check first that neither this repository, its open [pull requests](../../pulls) nor [SigmaHQ](https://github.com/SigmaHQ/sigma) already has a matching rule. Open one pull request per vulnerability. It adds a directory `rules/<year>/<month>/<vulnerability>/` with these files:

| File | Content |
|---|---|
| `*.yml` | Sigma rules with `status: experimental` and `(AI assisted)` in the `author` field. |
| `logs/*.jsonl` | Logs of the exploitation, one JSON object per line. Every rule must match at least one of them. Logs of benign activity and of a patched version are useful, too. |
| `AI-Generation-Rating.md` | The [rating](#ai-generation-rating) of every rule with its assumptions and known gaps. |
| `info.json` | Name, product, source and date of the vulnerability, and the expected number of matches for each rule and log file. |

An existing directory, for example [CVE-2026-110447](rules/2026/10/CVE-2026-110447), is a good template. Run `python tests/generate_directory.py` afterwards to update [DIRECTORY.md](DIRECTORY.md).

The tests described under [Validation](#validation) run for every pull request. Please run them locally before you submit it.

Pull requests are public. Only add logs that you are allowed to publish, and remove credentials and confidential or personal data first. Replace complete exploit payloads with `REDACTED` if the vulnerability was fixed only recently.

## Feedback

Reports about false positives, missed exploit variants and errors are welcome as [issues](../../issues).

## Support

There are several ways to support this project:

- **Lab environments.** Many exploited vulnerabilities affect appliances and proprietary software that can't be obtained freely, so they can't be reproduced here. Access to a lab environment, a test license or an installation image of a vulnerable version helps to close these gaps. The second table in [DIRECTORY.md](DIRECTORY.md#validated-vulnerabilities-without-sigma-rules) shows which vulnerabilities currently have no rules and why.
- **Logs.** Logs of exploitation activity, from a lab or a real incident, make it possible to create or improve rules without a reproduction. Logs of benign activity help to find false positives.
- **Sponsoring.** If these rules are useful to you, you can support this work financially via [GitHub Sponsors](https://github.com/sponsors/thomaspatzke).

To offer a lab environment or logs, please open an [issue](../../issues) that describes what you can provide, or write to [thomas@patzke.org](mailto:thomas@patzke.org) if you prefer to do this privately. Issues are public: do not post credentials, access details or logs with confidential or personal data there. Only provide environments and logs that you are allowed to share, and mention if logs must not be published in this repository.

## License

All contents of this repository, including rules and logs, are released under the [Detection Rule License (DRL) 1.1](LICENSE), the same license that SigmaHQ uses for its rules. It allows private and commercial use, as long as the author of a rule is credited when you share the rule or show its matches.
