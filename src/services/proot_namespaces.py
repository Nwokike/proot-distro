"""Argparse namespaces matching proot-distro's public command parsers.

IS_TERMUX-gated options (--isolated/--minimal/--no-*) are omitted because the app runs with IS_TERMUX=False.
"""

from __future__ import annotations

from types import SimpleNamespace


def _ns_install(
    image: str,
    name: str | None,
    override_arch: str | None = None,
    allow_insecure: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        image_ref=image,
        custom_container_name=name,
        override_arch=override_arch,
        allow_insecure=allow_insecure,
    )


def _ns_remove(
    target: str,
    *,
    image: bool = False,
    override_arch: str | None = None,
    verbose: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        target=target,
        image=image,
        override_arch=override_arch,
        verbose=verbose,
        quiet=quiet,
    )


def _ns_reset(name: str, quiet: bool = False) -> SimpleNamespace:
    return SimpleNamespace(
        container_name=name,
        quiet=quiet,
    )


def _ns_rename(orig: str, new: str) -> SimpleNamespace:
    return SimpleNamespace(orig_name=orig, new_name=new, quiet=False)


def _ns_backup(
    container: str,
    output: str,
    compression: str | None = None,
    verbose: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        container_name=container,
        output=output,
        compression=compression,
        verbose=verbose,
        quiet=quiet,
    )


def _ns_restore(archive: str, verbose: bool = False, quiet: bool = False) -> SimpleNamespace:
    return SimpleNamespace(archive=archive, verbose=verbose, quiet=quiet)


def _ns_copy(
    source: str,
    destination: str,
    *,
    move: bool = False,
    recursive: bool = True,
    verbose: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        source=source,
        destination=destination,
        verbose=verbose,
        quiet=quiet,
        move=move,
        recursive=recursive,
    )


def _ns_kill(
    target: str | None, all_sessions: bool = False, signal: str | None = None
) -> SimpleNamespace:
    # --all requires target to be None (absent); an empty string fails upstream validation.
    return SimpleNamespace(target=target, all=all_sessions, signal=signal)


def _ns_clear_cache(
    orphan: bool = False,
    build_cache: bool = False,
    verbose: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        orphan=orphan,
        build_cache=build_cache,
        verbose=verbose,
        quiet=quiet,
    )


def _ns_sync(
    source: str,
    destination: str,
    checksum: bool = True,
    delete: bool = False,
    verbose: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        source=source,
        destination=destination,
        checksum=checksum,
        delete=delete,
        verbose=verbose,
        quiet=quiet,
    )


# Fields shared by `login` and `run`. IS_TERMUX-gated fields are intentionally absent.
_LOGIN_RUN_COMMON = {
    "user": "root",
    "redirect_ports": False,
    "shared_home": False,
    "shared_tmp": False,
    "shared_x11": False,
    "bind": [],
    "emulator": None,
    "kernel": None,
    "hostname": None,
    "work_dir": None,
    "env": [],
    "detach": False,
}


def _ns_run(
    container: str,
    run_args: list[str],
    work_dir: str | None = None,
    *,
    get_proot_cmd: bool = False,
    **login_opts,
) -> SimpleNamespace:
    # get_proot_cmd must be True for in-process calls; False would execvpe and replace the app process.
    common = {**_LOGIN_RUN_COMMON, **login_opts}
    if work_dir is not None:
        common["work_dir"] = work_dir
    return SimpleNamespace(
        container_name=container,
        run_args=run_args,
        get_proot_cmd=get_proot_cmd,
        **common,
    )


def _ns_build(
    path: str = ".",
    dockerfile: str | None = None,
    tags: list[str] | None = None,
    build_args: list[str] | None = None,
    override_arch: str | None = None,
    target_stage: str | None = None,
    emulator: str | None = None,
    outputs: list[str] | None = None,
    install_as: str | None = None,
    no_cache: bool = False,
    verbose: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        path=path,
        dockerfile=dockerfile,
        tags=list(tags or []),
        build_args=list(build_args or []),
        override_arch=override_arch,
        target_stage=target_stage,
        emulator=emulator,
        outputs=list(outputs or []),
        install_as=install_as,
        no_cache=no_cache,
        verbose=verbose,
        quiet=quiet,
    )


def _ns_push(
    image_ref: str,
    override_arch: str | None = None,
    allow_insecure: bool = False,
    quiet: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        image_ref=image_ref,
        override_arch=override_arch,
        allow_insecure=allow_insecure,
        quiet=quiet,
    )


def _ns_login_get_proot_cmd(container: str, **login_opts) -> SimpleNamespace:
    """Build the namespace for `login <container> --get-proot-cmd`.

    get_proot_cmd must remain True; False would execvpe and replace the app process.
    """
    common = {**_LOGIN_RUN_COMMON, **login_opts}
    login_cmd = common.pop("login_cmd", [])
    common.pop("container_name", None)
    common.pop("get_proot_cmd", None)
    values = {
        "container_name": container,
        "fix_low_ports": False,
        "isolated": False,
        "minimal": False,
        "termux_home": False,
        "no_link2symlink": False,
        "no_sysvipc": False,
        "no_kill_on_exit": False,
        "get_proot_cmd": True,
        "login_cmd": list(login_cmd or []),
    }
    values.update(common)
    return SimpleNamespace(**values)
