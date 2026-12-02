#!/bin/sh
# ============================================================================
# Project agent-skill symlink helper - macOS / Linux
#
# Discovers skills under `<repo>/.agents/skills/<name>/SKILL.md` and creates
# relative symlinks under `<repo>/.claude/skills/<name>` so tools that only
# scan `.claude/skills` share the same definitions without duplicating files.
# ============================================================================
set -eu

SCRIPT_DIR=$(CDPATH= cd "$(dirname "$0")" && pwd)
REPO_ROOT=$(CDPATH= cd "$SCRIPT_DIR/.." && pwd)
SRC_ROOT="$REPO_ROOT/.agents/skills"
TARGET_ROOT="$REPO_ROOT/.claude/skills"

YES=0
FORCE=0
DRY_RUN=0
REMOVE=0

usage() {
    cat <<'EOF'
Usage: scripts/install-agents.sh [options]

Create project symlinks in ./.claude/skills pointing to ./.agents/skills.

Options:
  -h, --help      Show this help and exit.
  -y, --yes       Create (or remove with --remove) without prompting.
  --force         Replace an existing conflicting file, directory, or symlink.
  --dry-run       Show planned actions without modifying the filesystem.
  --remove        Remove symlinks in ./.claude/skills that point to ./.agents/skills.

Exit codes: 0 success or cancelled by user, 1 dependency/filesystem error, 2 usage error.
EOF
}

log() {
    printf '%s\n' "$*"
}

err() {
    printf 'error: %s\n' "$*" >&2
    exit 1
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        -h|--help)
            usage
            exit 0
            ;;
        -y|--yes)
            YES=1
            ;;
        --force)
            FORCE=1
            ;;
        --dry-run)
            DRY_RUN=1
            ;;
        --remove)
            REMOVE=1
            ;;
        *)
            printf 'error: unknown option: %s\n' "$1" >&2
            usage >&2
            exit 2
            ;;
    esac
    shift
done

check_dependencies() {
    for cmd in ln mkdir rm readlink rmdir; do
        if ! command -v "$cmd" >/dev/null 2>&1; then
            err "missing required command: $cmd"
        fi
    done

    if [ "$REMOVE" -eq 0 ] && [ ! -d "$SRC_ROOT" ]; then
        err "source skills directory not found: $SRC_ROOT"
    fi
}

discover_skills() {
    found=""
    for entry in "$SRC_ROOT"/*; do
        [ -d "$entry" ] || continue
        [ -f "$entry/SKILL.md" ] || continue
        name=$(basename "$entry")
        if [ -z "$found" ]; then
            found="$name"
        else
            found="$found
$name"
        fi
    done
    printf '%s' "$found"
}

confirm_action() {
    prompt_msg="$1"
    if [ "$YES" -eq 1 ]; then
        return 0
    fi
    printf '%s' "$prompt_msg"
    if ! IFS= read -r reply; then
        log ""
        return 1
    fi
    case "$reply" in
        [yY]|[yY][eE][sS])
            return 0
            ;;
        *)
            return 1
            ;;
    esac
}

remove_symlinks() {
    if [ ! -d "$TARGET_ROOT" ]; then
        log "Nothing to remove: $TARGET_ROOT does not exist."
        return 0
    fi

    if [ "$DRY_RUN" -eq 0 ]; then
        if ! confirm_action "Remove project skill symlinks from $TARGET_ROOT? [y/N]: "; then
            log "Aborted. No symlinks removed."
            return 0
        fi
    fi

    removed=0
    for entry in "$TARGET_ROOT"/*; do
        [ -L "$entry" ] || continue
        link_target=$(readlink "$entry")
        case "$link_target" in
            ../../.agents/skills/*)
                if [ "$DRY_RUN" -eq 1 ]; then
                    log "would remove: $entry -> $link_target"
                else
                    rm "$entry"
                    log "removed: $entry"
                fi
                removed=$((removed + 1))
                ;;
        esac
    done

    if [ "$DRY_RUN" -eq 0 ]; then
        rmdir "$TARGET_ROOT" 2>/dev/null || true
        rmdir "$REPO_ROOT/.claude" 2>/dev/null || true
    fi

    if [ "$removed" -eq 0 ]; then
        log "No matching symlinks found in $TARGET_ROOT."
    fi
}

install_symlinks() {
    skills=$(discover_skills)
    if [ -z "$skills" ]; then
        err "no skills with SKILL.md found under $SRC_ROOT"
    fi

    log "Source skills: $SRC_ROOT"
    log "Target path:   $TARGET_ROOT"
    log "Skills found:"
    printf '%s\n' "$skills" | while IFS= read -r name; do
        [ -n "$name" ] || continue
        log "  - $name (../../.agents/skills/$name)"
    done

    if [ "$DRY_RUN" -eq 0 ]; then
        if ! confirm_action "Create symlinks in $TARGET_ROOT for this project? [y/N]: "; then
            log "Aborted. No symlinks created."
            return 0
        fi
        mkdir -p "$TARGET_ROOT"
    fi

    printf '%s\n' "$skills" | while IFS= read -r name; do
        [ -n "$name" ] || continue
        dest="$TARGET_ROOT/$name"
        rel_target="../../.agents/skills/$name"

        if [ -L "$dest" ]; then
            current=$(readlink "$dest")
            if [ "$current" = "$rel_target" ]; then
                log "ok:      $dest -> $rel_target (already linked)"
                continue
            fi
            if [ "$FORCE" -ne 1 ]; then
                log "skip:    $dest points to '$current' (use --force to replace)"
                continue
            fi
            if [ "$DRY_RUN" -eq 1 ]; then
                log "would replace symlink: $dest -> $rel_target"
            else
                rm "$dest"
                ln -s "$rel_target" "$dest"
                log "updated: $dest -> $rel_target"
            fi
        elif [ -e "$dest" ]; then
            if [ "$FORCE" -ne 1 ]; then
                log "skip:    $dest already exists and is not a symlink (use --force to replace)"
                continue
            fi
            if [ "$DRY_RUN" -eq 1 ]; then
                log "would replace path: $dest -> $rel_target"
            else
                rm -rf "$dest"
                ln -s "$rel_target" "$dest"
                log "updated: $dest -> $rel_target"
            fi
        else
            if [ "$DRY_RUN" -eq 1 ]; then
                log "would link: $dest -> $rel_target"
            else
                ln -s "$rel_target" "$dest"
                log "linked:  $dest -> $rel_target"
            fi
        fi
    done
}

check_dependencies
if [ "$REMOVE" -eq 1 ]; then
    remove_symlinks
else
    install_symlinks
fi
