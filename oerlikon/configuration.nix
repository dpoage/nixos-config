{ config, pkgs, ... }:

{
  imports = [
    ../modules/core/profiles/laptop.nix
    ../modules/pattern/profiles/work.nix
    # oerlikon runs hyprland only; switch to niri-stack alongside myRice
    # when you migrate this host.
    ../modules/core/profiles/hyprland-stack.nix
  ];

  networking.hostName = "oerlikon";

  # Pattern CLI + netrc wiring (see modules/pattern/cli.nix for the bootstrap
  # dance the first rebuild after a reinstall needs).
  patternlabs.cli.enable = true;

  # Recipients in .sops.yaml.
  patternlabs.cli.netrcFile = ../secrets/netrc;
  patternlabs.compliance.rootPasswordFile = ../secrets/root-password;

  # Since kernel 6.18, alienware-wmi exposes this Alienware's thermal modes as
  # platform_profile, and its "performance" mode pins both fans at full boost
  # even when idle. laptop.nix's PLATFORM_PROFILE_ON_AC = "performance" was a
  # no-op under 6.12; on 6.18 it means constant max fans, so stay on balanced.
  services.tlp.settings.PLATFORM_PROFILE_ON_AC = "balanced";

  # The LG eDP panel on i915 (Meteor Lake) intermittently stays black after
  # hypridle's dpms off/on while i915 reports it active with PSR1 enabled; only
  # a full re-init (suspend, mode change) brought it back. With PSR disabled
  # at runtime, wakes from dpms off came back every time.
  boot.kernelParams = [ "i915.enable_psr=0" ];

  myTheme.palette = "gruvbox-dark";

  myUser = {
    name = "dpoage";
    fullName = "Dustin";
    home =
      { ... }:
      {
        imports = [
          ../modules/personal/home
          ./monitors.nix
          ./bazel-prune.nix
          ./container-prune.nix
        ];

        # Bazel's output base defaults to ~/.cache/bazel and grows into the
        # hundreds of GB; keep it on the big /data SSD (see ./storage.nix).
        # Every workspace path (so every worktree) gets its own output base;
        # what can be shared across them is the download cache, the fetched
        # external repos, and the action/CAS disk cache. Bazel GCs the disk
        # cache itself once it is idle. Wrappers that pass their own
        # --output_user_root/--disk_cache (the apollo dev container) are
        # unaffected; ./bazel-prune.nix caps those from outside.
        home.file.".bazelrc".text = ''
          startup --output_user_root=/data/cache/bazel
          common --repository_cache=/data/cache/repos
          common --repo_contents_cache=/data/cache/repo-contents
          build --disk_cache=/data/cache/build
          build --experimental_disk_cache_gc_max_size=100G
        '';

        myPrompt = {
          badges = [
            { icon = ""; label = "Pattern"; }
          ];
          kubernetes = true;
          gcloud = true;
          aws = true;
        };

        # Desktop bundle not enabled yet; for gruvbox+niri add `myRice = {
        # enable = true; compositor = "niri"; };` and import niri-stack.nix.
      };
  };

  system.stateVersion = "25.11";
}
