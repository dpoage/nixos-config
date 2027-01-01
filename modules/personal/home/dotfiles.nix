{ config, ... }:

{
  # Claude Code base config
  home.file.".claude/CLAUDE.md".source = ../dotfiles/CLAUDE.md;
  home.file.".claude/github-voice.md".source =
    ../dotfiles/agents/skills/github-voice/SKILL.md;

  # Agent skills (~/.agents/skills)
  home.file.".agents/skills/acceptance-brief/SKILL.md".source =
    ../dotfiles/agents/skills/acceptance-brief/SKILL.md;
  home.file.".agents/skills/translate/SKILL.md".source =
    ../dotfiles/agents/skills/translate/SKILL.md;
  home.file.".agents/skills/arbiter-architect/SKILL.md".source =
    ../dotfiles/agents/skills/arbiter-architect/SKILL.md;
  home.file.".agents/skills/oracle-rounds/SKILL.md".source =
    ../dotfiles/agents/skills/oracle-rounds/SKILL.md;
  home.file.".agents/skills/oracle-rounds/procedure.md".source =
    ../dotfiles/agents/skills/oracle-rounds/procedure.md;
  home.file.".agents/skills/oracle-rounds/casebook.md".source =
    ../dotfiles/agents/skills/oracle-rounds/casebook.md;
  home.file.".agents/skills/handoff/SKILL.md".source =
    ../dotfiles/agents/skills/handoff/SKILL.md;
  home.file.".agents/skills/doc-writer/SKILL.md".source =
    ../dotfiles/agents/skills/doc-writer/SKILL.md;
  home.file.".agents/skills/comment-compactor/SKILL.md".source =
    ../dotfiles/agents/skills/comment-compactor/SKILL.md;
  home.file.".agents/skills/module-design/SKILL.md".source =
    ../dotfiles/agents/skills/module-design/SKILL.md;
  home.file.".agents/skills/interface-contract/SKILL.md".source =
    ../dotfiles/agents/skills/interface-contract/SKILL.md;
  home.file.".agents/skills/design-review/SKILL.md".source =
    ../dotfiles/agents/skills/design-review/SKILL.md;
  home.file.".agents/skills/github-voice/SKILL.md".source =
    ../dotfiles/agents/skills/github-voice/SKILL.md;
  home.file.".agents/skills/bug-hunt/SKILL.md".source =
    ../dotfiles/agents/skills/bug-hunt/SKILL.md;
  home.file.".agents/skills/acceptance-replay/SKILL.md".source =
    ../dotfiles/agents/skills/acceptance-replay/SKILL.md;
  home.file.".agents/skills/premortem/SKILL.md".source =
    ../dotfiles/agents/skills/premortem/SKILL.md;
  home.file.".agents/skills/bend/SKILL.md".source =
    ../dotfiles/agents/skills/bend/SKILL.md;
  home.file.".agents/skills/type-driven-design/SKILL.md".source =
    ../dotfiles/agents/skills/type-driven-design/SKILL.md;
  home.file.".agents/skills/type-driven-design/cpp.md".source =
    ../dotfiles/agents/skills/type-driven-design/cpp.md;
  home.file.".agents/skills/type-driven-design/rust.md".source =
    ../dotfiles/agents/skills/type-driven-design/rust.md;
  home.file.".agents/skills/type-driven-design/go.md".source =
    ../dotfiles/agents/skills/type-driven-design/go.md;
  home.file.".agents/skills/type-driven-design/typescript.md".source =
    ../dotfiles/agents/skills/type-driven-design/typescript.md;
  home.file.".agents/skills/type-driven-design/python.md".source =
    ../dotfiles/agents/skills/type-driven-design/python.md;
  home.file.".agents/skills/type-driven-design/elixir.md".source =
    ../dotfiles/agents/skills/type-driven-design/elixir.md;
  home.file.".agents/skills/skill-review/SKILL.md".source =
    ../dotfiles/agents/skills/skill-review/SKILL.md;
  home.file.".agents/skills/hill-climb/SKILL.md".source =
    ../dotfiles/agents/skills/hill-climb/SKILL.md;
  home.file.".agents/skills/hill-climb/performance.md".source =
    ../dotfiles/agents/skills/hill-climb/performance.md;
  home.file.".agents/skills/hill-climb/ui.md".source =
    ../dotfiles/agents/skills/hill-climb/ui.md;
  home.file.".agents/skills/cloud-desk/SKILL.md".source =
    ../dotfiles/agents/skills/cloud-desk/SKILL.md;
  home.file.".agents/skills/cloud-desk/desk.sh".source =
    ../dotfiles/agents/skills/cloud-desk/desk.sh;
  home.file.".agents/skills/cloud-desk/_common.md".source =
    ../dotfiles/agents/skills/cloud-desk/_common.md;
  home.file.".agents/skills/cloud-desk/_slice.md".source =
    ../dotfiles/agents/skills/cloud-desk/_slice.md;
  home.file.".agents/skills/cloud-desk/_verify.md".source =
    ../dotfiles/agents/skills/cloud-desk/_verify.md;
  home.file.".agents/skills/cloud-desk/_hunt.md".source =
    ../dotfiles/agents/skills/cloud-desk/_hunt.md;
  home.file.".agents/skills/pattern-tickets/SKILL.md".source =
    ../dotfiles/agents/skills/pattern-tickets/SKILL.md;
  home.file.".agents/skills/pattern-tickets/wg.py" = {
    source = ../dotfiles/agents/skills/pattern-tickets/wg.py;
    executable = true;
  };
  home.file.".agents/skills/pattern-tickets/beads_sweep.py" = {
    source = ../dotfiles/agents/skills/pattern-tickets/beads_sweep.py;
    executable = true;
  };

  # OMP agent definitions (~/.omp/agent/agents)
  home.file.".omp/agent/agents/oracle.md".source =
    ../dotfiles/omp/agents/oracle.md;
  # Seat B: the same contract on the ORACLE_B model role.
  home.file.".omp/agent/agents/oracle-b.md".text =
    builtins.replaceStrings
      [ "name: oracle\n" "ORACLE model role" "\"@ORACLE\"" ]
      [ "name: oracle-b\n" "ORACLE_B model role" "\"@ORACLE_B\"" ]
      (builtins.readFile ../dotfiles/omp/agents/oracle.md);
  home.file.".omp/agent/agents/architect.md".source =
    ../dotfiles/omp/agents/architect.md;
  home.file.".omp/agent/agents/implementer.md".source =
    ../dotfiles/omp/agents/implementer.md;
  home.file.".omp/agent/agents/implementer-max.md".source =
    ../dotfiles/omp/agents/implementer-max.md;
  home.file.".omp/agent/agents/sweeper.md".source =
    ../dotfiles/omp/agents/sweeper.md;
  home.file.".omp/agent/agents/skill-reviewer.md".source =
    ../dotfiles/omp/agents/skill-reviewer.md;

  # OMP TTSR rules (~/.omp/agent/rules). Identity comes from programs.git so
  # the work profile's mkDefault override flows through.
  home.file.".omp/agent/rules/git-authorship.md".text =
    builtins.replaceStrings
      [ "@GIT_NAME@" "@GIT_EMAIL@" ]
      [ config.programs.git.settings.user.name config.programs.git.settings.user.email ]
      (builtins.readFile ../dotfiles/omp/rules/git-authorship.md);
  home.file.".omp/agent/rules/context-rollover.md".source =
    ../dotfiles/omp/rules/context-rollover.md;
  home.file.".omp/agent/rules/unverified-done.md".source =
    ../dotfiles/omp/rules/unverified-done.md;
  home.file.".omp/agent/rules/unpushed-session-end.md".source =
    ../dotfiles/omp/rules/unpushed-session-end.md;
  home.file.".omp/agent/rules/oracle-probe-evidence.md".source =
    ../dotfiles/omp/rules/oracle-probe-evidence.md;

  # OMP extensions (~/.omp/agent/extensions)
  home.file.".omp/agent/extensions/context-size-notice.ts".source =
    ../dotfiles/omp/extensions/context-size-notice.ts;

  # OMP model-role overlay: read-only layer over ~/.omp/agent/config.yml.
  # PI_CONFIG_FILES makes omp load it; per-key override, strict parse.
  home.file.".omp/agent/roles-overlay.yml".source =
    ../dotfiles/omp/roles-overlay.yml;
  home.sessionVariables.PI_CONFIG_FILES = "$HOME/.omp/agent/roles-overlay.yml";

  # OpenCode config
  xdg.configFile = {
    "opencode/opencode.json".source = ../dotfiles/opencode/opencode.json;
    "opencode/AGENTS.md".source = ../dotfiles/opencode/AGENTS.md;
    "opencode/ensemble.json".source = ../dotfiles/opencode/ensemble.json;
    "opencode/github-voice.md".source = ../dotfiles/agents/skills/github-voice/SKILL.md;
    "opencode/doc-style.md".source = ../dotfiles/agents/skills/doc-writer/SKILL.md;

    "opencode/agent/review.md".source = ../dotfiles/opencode/agent/review.md;
    "opencode/agent/explore.md".source = ../dotfiles/opencode/agent/explore.md;
    "opencode/agent/plan.md".source = ../dotfiles/opencode/agent/plan.md;
    "opencode/agent/test.md".source = ../dotfiles/opencode/agent/test.md;

    "opencode/commands/commit.md".source = ../dotfiles/opencode/commands/commit.md;
    "opencode/commands/pr.md".source = ../dotfiles/opencode/commands/pr.md;
    "opencode/commands/bd-ready.md".source = ../dotfiles/opencode/commands/bd-ready.md;
    "opencode/commands/review.md".source = ../dotfiles/opencode/commands/review.md;
    "opencode/commands/handoff.md".source = ../dotfiles/opencode/commands/handoff.md;
    "opencode/commands/test.md".source = ../dotfiles/opencode/commands/test.md;
  };
}
