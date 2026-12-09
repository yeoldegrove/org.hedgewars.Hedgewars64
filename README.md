# Hedgewars 64 Flatpak

This branch builds a Hedgewars fork that supports **64 teams per match**, with **at most 4 hedgehogs per team** (256 total), **64 team colors**, a **bottom-anchored, horizontally centered multi-column team HUD**, a **large red turn arrow for 10 seconds or until the hedgehog moves**, and **72 seeded teams** (64 human-playable plus 8 CPU) with nerdy team and hog names.

## Source

The source is the separate fork:

- <https://github.com/yeoldegrove/hedgewars64>
- base tag `1.0.3-64-base` at commit `36be8c2a8` (the exact official Hedgewars 1.0.3 source)
- release tag `1.0.3-64.5` at commit `e237c459dfb01c486d0b0056bbd049a2b29cb2ce` (previous releases: `1.0.3-64.4` at `077ce5c73ffaea5b97d4ba4736e0727a26df4b76`, `1.0.3-64.3` at `e02060e924aec1e672ca31354831c1044a9ffb84`, `1.0.3-64.2` at `20b6d1150962e04ecdfe27846f0c4acb97f7b4c4`, `1.0.3-64.1` at `d9ad53b71e949379587800abf9f4b8567811b173`)

The manifest pins the release commit and branch. To update the source, commit the change on the fork, tag it, then update `commit:` (and `SOURCE_REF` in the workflow) in this repository. The Flatpak `Version:` comes from the source AppStream release entry and must match the pinned source tag.

## Nix

The source fork is also a Nix flake, so the client and game server can be built and installed without Flatpak:

```bash
nix run github:yeoldegrove/hedgewars64
nix profile install github:yeoldegrove/hedgewars64
```

For a local checkout, run `nix build .#hedgewars64` and start `./result/bin/hedgewars`. See the [fork README](https://github.com/yeoldegrove/hedgewars64#nix) for details. The flake builds from source; it does not wrap the Flatpak bundle.

## Compatibility

- Network protocol is bumped to **60**. Unpatched Hedgewars 1.0.3 clients cannot join these rooms.
- Existing 8-hog team files load only the first 4 hogs.
- Old 8-hog saves and demos are not compatible; regenerate them.

## Build

```bash
git submodule update --init --recursive
flatpak-builder --user --install --force-clean build-dir org.hedgewars.Hedgewars64.yaml
flatpak run org.hedgewars.Hedgewars64
```

After every successful build on the `hedgewars64` branch, the workflow publishes a GitHub Release named `Hedgewars 64 build <run>.<attempt> (<source tag>)` with both `.flatpak` bundles attached as release assets. When the pinned source commit is tagged, the release is marked as the latest release with the tag in its name; untagged commits stay pre-releases. It also uploads the bundles as GitHub Actions artifacts.

Latest releases: https://github.com/yeoldegrove/org.hedgewars.Hedgewars64/releases

## Download a build

Each successful workflow run on the `hedgewars64` branch uploads two GitHub Actions artifacts:

- `org.hedgewars.Hedgewars64-x86_64.flatpak`
- `org.hedgewars.Hedgewars64-aarch64.flatpak`

To install the latest build:

1. Open the repository's **Actions** tab and select **Build and Publish Flatpak**.
2. Open the latest successful run on the `hedgewars64` branch.
3. Download the artifact for your architecture under **Artifacts**.
4. Unzip the downloaded artifact and install it:

```bash
unzip org.hedgewars.Hedgewars64-x86_64.flatpak.zip
flatpak install --user ./org.hedgewars.Hedgewars64.flatpak
flatpak run org.hedgewars.Hedgewars64
```

With the GitHub CLI, the x86_64 artifact can be downloaded directly:

```bash
gh run download --repo yeoldegrove/org.hedgewars.Hedgewars64 \
  --name org.hedgewars.Hedgewars64-x86_64.flatpak
```

GitHub may require you to be signed in to download workflow artifacts. The published release assets are directly downloadable from the Releases page.
