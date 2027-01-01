{
  description = "Type to Fight : environnement des scripts (export, captures, itch.io)";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      lib = nixpkgs.lib;
      systems = [ "x86_64-linux" "aarch64-linux" ];
      forAll = f: lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
      # Godot suit la version du projet : config/features "4.8" -> paquet godot_4_8
      features = lib.findFirst (lib.hasPrefix "config/features=") "" (lib.splitString "\n" (builtins.readFile ./project.godot));
      version = builtins.match ".*\"([0-9]+)[.]([0-9]+)\".*" features;
      paquet = if version == null then "godot" else "godot_${lib.concatStringsSep "_" version}";
    in {
      devShells = forAll (pkgs: {
        default = pkgs.mkShell {
          packages = with pkgs; [
            (pkgs.${paquet} or (throw "${paquet} absent du nixpkgs verrouillé : lancer nix flake update"))
            (python3.withPackages (p: [ p.pillow ])) # generate_itchio.sh, tools/generate_*.py
            ffmpeg                                 # generate_media.sh, promo_video.sh
            zip                                    # export_html5.sh
            podman                                 # build_snap.sh (image officielle de snapcraft)
            squashfsTools                          # build_snap.sh (contrôle du .snap)
          ];
          # godot du shell, prioritaire sur celui du système ou de ~/Apps
          shellHook = ''
            export GODOT="$(command -v godot)"
          '';
        };
      });
    };
}
