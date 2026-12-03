# ------------------------------------ #
#          Beryllium OS Micro          #
#                                      #
# I'm crying, pls no more optimisation #
# ------------------------------------ #

# Process stuffs
pv = {}  # Process variable container storage
pvn = {}  # Process names list
pvd = {}  # Process control data
pid_seq = -1  # PID sequence number. No need for advanced logic here.
pid_act = []  # Active process list
# It's a stack effectively, since we are operating on one thread.


class Unset:  # None 2.0
    pass


# Backend functions
def pid_alloc(pr_name: str, owner: str, resume: bool) -> int:
    # Allocate a pid and variable storage for that process.
    global pid_seq, pid_act
    if resume and pr_name in pvn:
        res = pvn[pr_name]
        return res
    # Fall through otherwise
    pid_seq += 1
    pv[pid_seq] = {}
    pvd[pid_seq] = []
    pvd[pid_seq].append(pr_name)  # id 0, name.
    pvd[pid_seq].append(resume)  # id 1, resumable task.
    pvd[pid_seq].append(owner)  # id 2, owner name.
    pvd[pid_seq].append(1)  # id 3, status, 0 Active, 1 Sleep, 2 Zombie.
    pvn[pr_name] = pid_seq
    return pid_seq


def pid_free(pid: int) -> bool:
    # End a task and wipe it's memory, returns False when stuff was tampered with.
    res = True
    if pid in pv:
        if not pvd[pid][1]:
            pvn.pop(pvd[pid][0])
            pvd.pop(pid)
            pv.pop(pid)
        else:
            pvd[pid][3] = 1
    else:
        res = False
    return res


def pid_activate(pid: int) -> bool:
    # Add pid in list of active pids.
    if pid in pv and pid not in pid_act:
        pid_act.append(pid)
        pvd[pid][3] = 0
        return True
    else:
        return False


def pid_deactivate() -> None:
    # Removes active pid from pid list.
    pid_act.pop()


# Frontend functions
def get_pid() -> int:
    # Get current active pid
    return pid_act[-1]


def get_parent_pid() -> int:
    # Get parent pid
    return pid_act[-2]


def backtrack_to_process(pid: int) -> None:
    if get_pid() == pid:
        return
    if pid in pid_act:
        while get_pid() != pid:
            end_process()
    else:
        pid_activate(pid)


def vr(varn: str, dat=Unset, pid: int = None):
    """
    Set / Get a variable in container storage.

    You can safely pass None to be set as a value.
    """
    res = None
    if pid is None:
        pid = get_pid()
    if dat is Unset:
        # print(f"GET [{pid}][{varn}]")
        res = pv[pid][varn]
    else:
        # print(f"SET [{pid}][{varn}] = {dat}")
        pv[pid][varn] = dat
    return res


def vra(varn: str, dat, pid: int = None) -> None:
    """
    Variable append.
    Append to a variable in container storage.

    You can safely pass None to be appended.
    """
    if pid is None:
        pid = get_pid()
    # print(f"APPEND [{pid}][{varn}] + {dat}")
    pv[pid][varn].append(dat)


def vrp(varn: str, dat=1, pid: int = None) -> None:
    """
    Variable plus.
    Add something to a variable in container storage.

    Adds 1 by default.
    """
    if pid is None:
        pid = get_pid()
    # print(f"ADD [{pid}][{varn}] + {dat}")
    pv[pid][varn] += dat


def vrm(varn: str, dat=1, pid: int = None) -> None:
    """
    Variable minus.
    Subtract something to a variable in container storage.

    Subtracts 1 by default.
    """
    if pid is None:
        pid = get_pid()
    # print(f"SUB [{pid}][{varn}] - {dat}")
    pv[pid][varn] -= dat


def vrd(varn: str, pid: int = None) -> None:
    """
    Variable delete.

    Delete a variable from container storage.
    """
    if pid is None:
        pid = get_pid()
    # print(f"DEL [{pid}][{variable_name}]")
    del pv[pid][varn]


def launch_process(pr_name: str, owner: str = "Nobody", resume: bool = False) -> int:
    # Get a pid, and activate it immediately.
    if not resume:
        pr_name_og = pr_name
        pr_name_inc = 1
        while pr_name in pvn:
            pr_name = pr_name_og + str(pr_name_inc)
            pr_name_inc += 1
    tmppid = pid_alloc(pr_name, owner=owner, resume=resume)
    pid_activate(tmppid)
    # print("Launched process:", pr_name, tmppid)
    return tmppid


def rename_process(pr_name: str) -> None:
    # Rename current process to target name.
    if pr_name != pvd[get_pid()][0]:
        pr_name_og = pr_name
        pr_name_inc = 1
        while pr_name in pvn:
            pr_name = pr_name_og + str(pr_name_inc)
            pr_name_inc += 1
        pvn.pop(pvd[get_pid()][0])
        pvn[pr_name] = get_pid()
        pvd[get_pid()][0] = pr_name
        # print("Renamed process:", pr_name, get_pid())


def end_process() -> None:
    # End current process.
    # print("End process:", pvd[get_pid()][0], get_pid())
    pid_free(get_pid())
    pid_deactivate()


def clear_process_storage() -> None:
    pv.pop(get_pid())
    pv[get_pid()] = {}


# Allocate kernel task
launch_process("kernel", "root", True)  # pid will always be 0
vr("Version", "unknown")

vr("dmesg", [])
vr("access_log", [])
vr("consoles", {})
vr("console_manual", [])  # Manual consoles are never auto-attached.
vr("console_active", None)
vr("ndmesg", False)  # disable dmesg for ram
# run _ndmesg from the shell to properly trigger it
vr("root", "/Beryllium")
vr("mounts", {0: "/"})

# Core board libs
try:
    import gc

    gc.enable()

    from sys import implementation, platform, modules, exit

    import busio
    from microcontroller import cpu
    from storage import remount, VfsFat, mount, getmount
    from os import chdir, rmdir, mkdir, sync, getcwd, listdir, remove, sync, stat
    from math import trunc
    import time

    from jcurses import jcurses
    import cptoml
    from lj_colours import lJ_Colours as colors
    from vfs import FlashVfs, BindVfs, TmpFS, MountTable
    from traceback import format_exception
except ImportError:
    print("FATAL: Core libraries loading failed")

    from sys import exit

    exit(1)

# Virtual filesystem wiring: flash adapter + mount table with the root bind.
vfs_flash = FlashVfs()
vfs_root_bind = BindVfs(vfs_flash, pv[0]["root"])
vfs_table = MountTable()
vfs_table.mount("/", vfs_root_bind)
vr("vfs", vfs_table)
vr("vfs_flash", vfs_flash)
vr("cwd", ("/", None), pid=0)

vers = cptoml.fetch("git_tag", "BERYLLIUM")
if vers is not None:
    vr("Version", vers)
del vers

global console
try:
    from usb_cdc import console

    if console is not None:
        # USB can disconnect during I/O. Let the shell return to console selection.
        console.timeout = 0
        console.write_timeout = 0.1
    pv[0]["consoles"]["ttyUSB0"] = console
    vr("console_active", "ttyUSB0")
except ImportError:
    try:
        global virtUART
        from virtUART import virtUART

        console = virtUART()
        pv[0]["consoles"]["ttyUART0"] = console
        vr("console_active", "ttyUART0")
    except ImportError:
        from sys import exit

        exit(1)

print("[    0.00000] Core modules loaded")
pv[0]["dmesg"].append("[    0.00000] Core modules loaded")

vr("digitalio_store", {})
vr("analogio_store", {})

# Exit code holder, has to be global for everyone to be able to see it.
vr("Exit", False)
vr("Exit_code", 0)

# Hardware autodetect vars, starts assuming everything is missing
vr("sdcard_fs", False)

# vr("uptimee", -time.monotonic())
# using uptimee as an offset, this way uptime + time.monotonic = 0 at this very moment and it goes + from here on out
vr("uptimee", 0)
# But real uptime is better
print("[    0.00000] Timings reset")
pv[0]["dmesg"].append("[    0.00000] Timings reset")

# dmtex previous end holder
pv[0]["oend"] = "\n"  # needed to mask print

# Script break to replace python break statement
pv[0]["Break"] = False

try:
    term = jcurses()  # the main curses entity, used primarily for based.shell()
    term.hold_stdout = True  # set it to buffered by default
    term.console = console
    term.nwrite(colors.reset_s_format)
    print("[    0.00000] Jcurses init complete")
    pv[0]["dmesg"].append("[    0.00000] Jcurses init complete")
except ImportError:
    print("FATAL: FAILED TO INIT JCURSES")
    exit(0)


def dmtex(
    texx: str = None, end: str = "\n", timing: bool = True, force: bool = False
) -> None:
    # Persistent offset, Print "end=" preserver

    # current time since kernel start rounded to 5 digits
    ct = "%.5f" % (pv[0]["uptimee"] + time.monotonic())

    # used to disable the time print
    strr = "[{}{}] {}".format((11 - len(ct)) * " ", str(ct), texx) if timing else texx

    if (not term.dmtex_suppress) or force:
        term.write(strr, end=end)  # using the provided end

    """
    if the oend of the last print is a newline we add a new entry
    otherwise we go to the last one and we add it along with the old oend
    """

    if not pv[0]["ndmesg"]:
        if "\n" == pv[0]["oend"]:
            pv[0]["dmesg"].append(strr)
        elif (len(pv[0]["oend"].replace("\n", "")) > 0) and (
            "\n" in pv[0]["oend"]
        ):  # there is hanging text in old oend
            pv[0]["dmesg"][-1] += pv[0]["oend"].replace("\n", "")
            pv[0]["dmesg"].append(strr)
        else:
            pv[0]["dmesg"][-1] += pv[0]["oend"] + strr
        pv[0]["oend"] = end  # oend for next


# From now on use dmtex
dmtex("Dmesg ready")

try:
    from neopixel_write import neopixel_write
except ImportError:
    pass  # no big deal, this just isn't a neopixel board

# Board specific configurations
defaultoptions = {  # default configuration, in line with the manual (default value, type, allocates pin bool)
    "led": ("LED", str),
    "ledtype": ("generic", str),
    "serial_console_enabled": (True, bool),
    "usb_msc_available": (False, bool),
    "usb_hid_available": (False, bool),
    "usb_midi_available": (False, bool),
    "wifi_available": (False, bool),
    "ble_available": (False, bool),
    "blc_available": (False, bool),
    "usb_msc_enabled": (False, bool),
    "usb_hid_enabled": (False, bool),
    "usb_midi_enabled": (False, bool),
    "fs_label": ("BERYLLIUM", str),
    "DEBUG": (False, bool),
}

# General options
dmtex("Options loaded:")
for optt in list(defaultoptions.keys()):
    optt_dt = cptoml.fetch(optt, "BERYLLIUM")
    try:
        if isinstance(optt_dt, defaultoptions[optt][1]):
            dmtex(
                "\t"
                + colors.green_t
                + "√"
                + colors.endc
                + " "
                + optt
                + "="
                + str(optt_dt),
                timing=False,
            )
        else:
            raise KeyError
    except KeyError:
        try:
            vfs_flash.begin_write()
            try:
                optt_dt = defaultoptions[optt][0]
                cptoml.put(optt, optt_dt, "BERYLLIUM")
                dmtex(
                    colors.green_t
                    + "Updated: "
                    + colors.endc
                    + optt
                    + "="
                    + str(optt_dt),
                    timing=False,
                )
            finally:
                vfs_flash.end_write()
        except RuntimeError:
            dmtex("Could not update /settings.toml, usb access is enabled.")
            term.hold_stdout = True  # set it to buffered by default
            term.flush_writes()
            exit(0)
    del optt, optt_dt

del defaultoptions


def systemprints(mod: int, tx1: str, tx2: str = None) -> None:
    dmtex(colors.white_t + "[ " + colors.endc, timing=False, end="")

    mods = {
        1: lambda: dmtex(colors.green_t + "OK", timing=False, end=""),
        2: lambda: dmtex(colors.magenta_t + "..", timing=False, end=""),
        3: lambda: dmtex(colors.red_t + "FAILED", timing=False, end=""),
        4: lambda: dmtex(colors.red_t + "EMERG", timing=False, end=""),
        5: lambda: dmtex(colors.white_t + "SKIP", timing=False, end=""),
    }
    mods[mod]()
    dmtex(colors.white_t + " ] " + colors.endc + tx1, timing=False)
    if tx2 is not None:
        dmtex("    -> ", timing=False, end="")
        dmtex(tx2, timing=False)


dmtex("Load complete")


class be:
    devices = {}  # DEVICE: [id]
    code_cache = {}  # file path: compiled_code
    compl_width = None  # cached terminal columns for completion display
    scheduler = []  # list of lists, [check func, pid, prio, run func]

    def setbreak() -> None:
        pv[0]["Break"] = True

    def chkbreak() -> bool:
        if pv[0]["Break"]:
            pv[0]["Break"] = False
            return True
        return False

    def deinit_consoles() -> None:
        for i in vr("consoles", pid=0).keys():
            if hasattr(pv[0]["consoles"][i], "deinit"):
                pv[0]["consoles"][i].deinit()
                pv[0]["consoles"].pop(i)
                if i in pv[0]["console_manual"]:
                    pv[0]["console_manual"].remove(i)
                print(f"Deinit console {i}")

    class api:
        vfs = vfs_table

        class tasks:
            def run() -> None:
                starting_pid = get_pid()
                to_run = {}
                for i in range(len(be.scheduler)):
                    try:
                        pid_activate(be.scheduler[i][1])
                        res = be.scheduler[i][0]()
                        pid_deactivate()
                        if res:
                            prio = be.scheduler[i][2]
                            if prio not in to_run:
                                to_run[prio] = []
                            to_run[prio].append(i)
                    except KeyboardInterrupt:
                        backtrack_to_process(starting_pid)
                        return
                    except:
                        backtrack_to_process(starting_pid)
                if to_run:
                    ran_low = False
                    k = list(to_run.keys())
                    k.sort()
                    k.reverse()
                    for i in k:
                        for j in range(len(to_run[i])):
                            task = be.scheduler[to_run[i][j]]
                            if i < 50:
                                if ran_low:
                                    return
                                else:
                                    ran_low = True
                            try:
                                pid_activate(task[1])
                                task[3]()
                            except KeyboardInterrupt:
                                backtrack_to_process(starting_pid)
                                return
                            except:
                                pass
                            backtrack_to_process(starting_pid)

            def add(name: str, priority: int, check_func, run_func) -> int:
                """
                Create a background task and adds it to the scheduler.
                Returns the new task's pid.
                """
                if (not isinstance(priority, int)) or priority > 100 or priority < 0:
                    raise ValueError("Priority must be 0 to 100")
                tmppid = launch_process(name, resume=True)
                pid_deactivate()
                pvd[tmppid][3] = 1
                be.scheduler.append([check_func, tmppid, priority, run_func])
                return tmppid

            def rm(pid: int) -> bool:
                for i in range(len(be.scheduler)):
                    if be.scheduler[i][1] == pid:
                        be.scheduler.pop(i)
                        pvd[pid][1] = False
                        pid_free(pid)
                        return True
                return False

        class security:
            class auth:
                """
                Authenticator function.

                Stores a private key into a hopefully truly private variable.
                It should never leak any info regarding the key.

                Vulnerable to just reading the memory manually.
                """

                def __init__(self, value):
                    pr = value
                    kid = None

                    def key(value, auth_id=None):
                        if auth_id is not None and auth_id != kid:
                            raise RuntimeError("Tampered authenticator")
                        if (not isinstance(pr, type(value))) or pr != value:
                            [(lambda x: x * x)(i) for i in range(80000)]  # Penalty
                            return False
                        return pr == value

                    kid = id(key)

                    def idfu() -> int:
                        return kid

                    self.key = key
                    self.id = idfu

            class VObject:
                """
                A virtual object, proxying another object with limited permissions, set at creation.

                This way of doing things is private variables for CircuitPython.
                However note that CPython's `inspect` module can still find it.
                """

                def __init__(
                    self,
                    target,  # The real object
                    attr_whitelist,  # If None, the other filters apply
                    attr_blacklist,  # Same
                    writes: bool,  # Permit calling functions and setting attributes
                ):
                    _target = target  # Private variables (not accessible via self)
                    _whitelist = set(attr_whitelist) if attr_whitelist else None
                    _blacklist = set(attr_blacklist) if attr_blacklist else None
                    _writes = writes

                    class _Proxy:
                        def __getattr__(_, name):
                            if (_whitelist and name not in _whitelist) or (
                                _blacklist and name in _blacklist
                            ):
                                raise AttributeError(
                                    f'Access to "{name}" is restricted.'
                                )

                            attr = getattr(_target, name)
                            if callable(attr):  # Proxy method calls
                                if not _writes:
                                    raise AttributeError(
                                        f'Calls to "{name}" are restricted.'
                                    )
                                return lambda *args, **kwargs: attr(*args, **kwargs)
                            return attr

                        def __setattr__(_, name: str, value) -> None:
                            if (
                                (_whitelist and name not in _whitelist)
                                or (_blacklist and name in _blacklist)
                                or not _writes
                            ):
                                raise AttributeError(
                                    f"Access to '{name}' is restricted."
                                )
                            setattr(_target, name, value)

                        def __dir__(_) -> list:
                            return dir(_target)

                    self._proxy = _Proxy()

                def __getattr__(self, name: str):
                    return getattr(
                        self._proxy, name
                    )  # Delegate attributes to the internal proxy.

                def __setattr__(self, name: str, value) -> None:
                    return setattr(self._proxy, name, value)  # Same

                def __dir__(self):
                    return dir(self._proxy)  # Delegate `dir()` to the internal proxy.

            class SafeExec:
                def __init__(self):
                    self._globals = {}

                def add_object(
                    self,
                    obj,
                    name=None,  # Variable name in scope override
                    whitelist=None,  # Reference VObject comments
                    blacklist=None,
                    writes: bool = False,
                ):
                    """Adds a restricted object inside exec()."""
                    if name is None:
                        try:
                            name = obj.__name__
                        except:
                            raise RuntimeError("No name on nameless object")
                    self._globals[name] = VObject(obj, whitelist, blacklist, mode)

                def add_variable(self, **kwargs):
                    """Adds variables that can be modified inside exec but don't affect outside."""
                    for key, value in kwargs.items():
                        if isinstance(value, (int, float, str, bool, type(None))):
                            self._globals[key] = value  # Immutable types are fine
                        elif isinstance(value, list):
                            self._globals[key] = list(value)
                        elif isinstance(value, tuple):
                            self._globals[key] = tuple(value)
                        elif isinstance(value, set):
                            self._globals[key] = set(value)
                        elif isinstance(value, dict):
                            self._globals[key] = dict(value)
                        else:
                            raise TypeError(
                                f"Type: {type(value).__name__}, cannot be copied"
                            )

                def run(self, code):
                    """Executes the given code in the constructed isolated environment."""
                    exec(code, self._globals, {})

        def getvar(var: str):
            """
            Get a system user variable without mem leaks
            """
            if var in be.based.user_vars.keys():
                return be.based.user_vars[var]
            elif var in be.based.system_vars.keys():
                return be.based.system_vars[var]

        def setvar(var: str, data=None, system: bool = False) -> None:
            """
            Set a user variable without mem leaks
            No handbreak installed.
            data=None deletes
            """
            if system:
                if var in be.based.system_vars.keys():
                    del be.based.system_vars[var]
                if data is not None:
                    be.based.system_vars.update({var: data})
            else:
                if var in be.based.user_vars.keys():
                    del be.based.user_vars[var]
                if data is not None:
                    be.based.user_vars.update({var: data})

        def xarg(rinpt: str = None, fn: bool = False) -> dict:
            """
            Proper argument parsing for be.
            Send your input stream to here and you will receive a dict in return

            The return dict contains these items:
                "w" for the words that don't belong to a specific option.
                    Example: "ls /bin", "/bin" is gonna be returned in "w"
                "hw" for the words, that were hidden due to an option.
                    Example: "ls -a /bin", "/bin" is not gonna be in "w"
                    as it is a part of "o" but will be in "hw".
                "aw" for all the words, including those that were hidden
                    due to an option.
                    Example: "ls -la amogus -v sus test" is gonna return
                    ["amogus", "sus", "test"] in that specific order.
                "o" for all the options, with their respective values.
                    Example: "ls -a /bin", {"a": "/bin"} is gonna be in "o"
                    If a flag appears more than once, "o" holds only the
                    LAST value seen.
                "mo" for all the options, but as lists of every value seen,
                    in the order they were given.
                    Example: "grep -e foo -e bar", {"e": ["foo", "bar"]}
                    is gonna be in "mo". Flags given without a value are
                    recorded as None entries.
                "n" if False is passed to fn, contains the filename

            Variables automatically converted to their values.
            GPIO variables unaffected.
            """

            if rinpt is None:
                rinpt = be.based.user_vars["argj"]

            lexed = be.based._lex_scan(rinpt)

            options = {}
            multi_options = {}
            words = []
            hidwords = []
            allwords = []

            def _record_option(entry, value):
                options[entry] = value
                multi_options.setdefault(entry, []).append(value)

            def _expand_seg(seg: str):
                # $vars and GPIO pseudo-vars expand at segment start;
                # returns seg untouched when nothing matches
                if seg.startswith("$"):
                    return be.api.adv_input(seg[1:])
                if seg.startswith("gp#") and seg[3:] in be.devices["gpiochip"][0].pins:
                    pin_name = seg[3:]
                    if pin_name in pv[0]["digitalio_store"]:
                        return str(pv[0]["digitalio_store"][pin_name].value)
                    if be.devices["gpiochip"][0].is_free(pin_name):
                        tmp_gpio = be.devices["gpiochip"][0].input(pin_name)
                        val = str(tmp_gpio.value)
                        tmp_gpio.deinit()
                        return val
                    term.write("Could not allocate GPIO " + pin_name)
                    return seg
                if seg.startswith("adc#") and seg[4:] in be.devices["gpiochip"][0].pins:
                    pin_name = seg[4:]
                    if pin_name in pv[0]["analogio_store"]:
                        return str(pv[0]["analogio_store"][pin_name].value)
                    if pin_name in pv[0]["digitalio_store"]:
                        return str(pv[0]["digitalio_store"][pin_name].value)
                    if be.devices["gpiochip"][0].is_free(pin_name):
                        tmp_gpio = be.devices["gpiochip"][0].adc(pin_name)
                        val = str(tmp_gpio.value)
                        if pin_name not in pv[0]["analogio_store"]:
                            tmp_gpio.deinit()
                        return val
                    term.write("Could not allocate GPIO " + pin_name)
                    return seg
                if (
                    seg.startswith("adcv#")
                    and seg[5:] in be.devices["gpiochip"][0].pins
                ):
                    pin_name = seg[5:]
                    if pin_name in pv[0]["digitalio_store"]:
                        return str(pv[0]["digitalio_store"][pin_name].value)
                    if pin_name in pv[0]["analogio_store"]:
                        tmp_gpio = pv[0]["analogio_store"][pin_name]
                    elif be.devices["gpiochip"][0].is_free(pin_name):
                        tmp_gpio = be.devices["gpiochip"][0].adc(pin_name)
                    else:
                        term.write("Could not allocate GPIO " + pin_name)
                        return seg
                    val = str(tmp_gpio.value * (tmp_gpio.reference_voltage / 65535))
                    if pin_name not in pv[0]["analogio_store"]:
                        tmp_gpio.deinit()
                    return val
                return seg

            def _expand_word(word: str, quoted: bool) -> str:
                # quoted/escaped words expand per segment, bare words whole
                if quoted:
                    parts = []
                    for seg in word.split(" "):
                        if seg:
                            parts.append(_expand_seg(seg))
                        else:
                            parts.append(seg)
                    return " ".join(parts)
                return _expand_seg(word)

            r = 0 if fn else 1
            n = False  # in keyword
            entry = None  # keyword

            for i in range(r, len(lexed)):
                word, quoted = lexed[i]
                if quoted:
                    # never parses as an option: a value when one is expected
                    word = _expand_word(word, True)
                    if n:
                        _record_option(entry, word)
                        hidwords.append(word)
                        n = False
                    else:
                        words.append(word)
                    allwords.append(word)
                elif n:
                    word = _expand_seg(word)
                    if word.startswith("-"):
                        _record_option(entry, None)  # no value for the previous one
                        entry = word[1 + (int(word.startswith("--"))) :]
                        # leaving n = True
                    else:
                        _record_option(entry, word)
                        hidwords.append(word)
                        allwords.append(word)
                        n = False
                else:
                    word = _expand_seg(word)
                    if word.startswith("-"):
                        if len(word) == 1:
                            words.append(word)
                            allwords.append(word)
                        else:
                            entry = word[1 + (int(word.startswith("--"))) :]
                            n = True
                    else:
                        words.append(word)
                        allwords.append(word)
            if n:  # we have incomplete keyword
                _record_option(entry, None)

            argd = {
                "w": words if words != [""] else [],
                "hw": hidwords,
                "aw": allwords,
                "o": options,
                "mo": multi_options,
            }

            if r == 1:  # add the filename
                argd.update({"n": lexed[0][0] if len(lexed) else ""})
            return argd

        class fs:
            def _collapse(path: str) -> str:
                """
                Normalize separators and dot-segments in a path.
                """
                if not path:
                    return path
                while "//" in path:
                    path = path.replace("//", "/")
                absolute = path[0] == "/"
                parts = []
                for part in path.split("/"):
                    if part in ["", "."]:
                        continue
                    if part == "..":
                        if len(parts):
                            parts.pop()
                        elif not absolute:
                            parts.append(part)
                    else:
                        parts.append(part)
                if absolute:
                    return "/" + "/".join(parts) if len(parts) else "/"
                if len(parts):
                    return "/".join(parts)
                return "."

            def getcwd() -> str:
                """
                Kernel-owned cwd: element 0 native (flash world) or element 1
                virtual-mount path.
                """
                cwd = vr("cwd", pid=0)
                return cwd[1] if cwd[1] is not None else cwd[0]

            def _nativize(res: str) -> str:
                # Absolutize a resolve() output against the kernel cwd.
                if res.startswith("/"):
                    return res
                cwd = vr("cwd", pid=0)
                if cwd[1] is not None:
                    res = pv[0]["root"] + cwd[1] + "/" + res
                else:
                    res = cwd[0] + "/" + res
                return be.api.fs._collapse(res)

            def _virtual_of(native: str):
                if native == pv[0]["root"]:
                    return "/"
                if native.startswith(pv[0]["root"] + "/"):
                    return native[len(pv[0]["root"]) :]
                return None

            def _routed(native: str):
                # (vfs, path) for a native absolute path; virtual mounts win.
                virtual = be.api.fs._virtual_of(native)
                if virtual is not None:
                    entry, within = vfs_table.route(virtual)
                    if entry[1] is not vfs_root_bind:
                        return entry[1], within
                return vfs_flash, native

            def cwd_path() -> str:
                native, virtual = vr("cwd", pid=0)
                return "&" + native if virtual is None else virtual

            def chdir(target: str) -> None:
                rootp = pv[0]["root"]
                cwd = vr("cwd", pid=0)
                if target.startswith(rootp):
                    # Native-form path (olddir restore compatibility).
                    if vfs_flash.isdir(target) == 1:
                        vr("cwd", (target, None), pid=0)
                        return
                    raise OSError("Not a directory: " + target)
                native = be.api.fs.resolve(target)
                if native.startswith("/"):
                    native = be.api.fs._collapse(native)
                elif cwd[1] is not None:
                    # Bare word inside a virtual mount.
                    native = None
                else:
                    # Bare word in the flash world: absolutize on the cwd.
                    native = be.api.fs._collapse(cwd[0] + "/" + target)
                if native is None:
                    virtual = be.api.fs._collapse(cwd[1] + "/" + target)
                    entry, within = vfs_table.route(virtual)
                    if entry[1].isdir(within) != 1:
                        raise OSError("Not a directory: " + target)
                    if entry[1] is vfs_root_bind:
                        vr("cwd", (be.api.fs._collapse(rootp + virtual), None), pid=0)
                    else:
                        vr("cwd", (None, virtual), pid=0)
                    return
                if not native.startswith(rootp):
                    # Foreign &-world native path.
                    if vfs_flash.isdir(native) == 1:
                        vr("cwd", (native, None), pid=0)
                        return
                    raise OSError("Not a directory: " + target)
                virtual = native[len(rootp) :] or "/"
                entry, within = vfs_table.route(virtual)
                if entry[1].isdir(within) != 1:
                    raise OSError("Not a directory: " + target)
                if entry[1] is vfs_root_bind:
                    vr("cwd", (native, None), pid=0)
                else:
                    vr("cwd", (None, virtual), pid=0)

            def resolve(back: str = None) -> str:
                """
                Beryllium standard api path translation.
                Removes the need to account for /{pv[0]["root"]}
                """
                res = ""
                userr = be.based.system_vars["USER"].lower()
                if userr != "root":
                    hd = pv[0]["root"] + "/home/" + be.based.system_vars["USER"].lower()
                else:
                    hd = "/"
                if back is None:
                    cwd = vr("cwd", pid=0)
                    if cwd[1] is not None:
                        return cwd[1]
                    a = be.api.fs._collapse(cwd[0])
                    if a.startswith(hd):
                        res = "~" + a[len(hd) :]
                    elif a == "/":
                        res = "&/"
                    elif a == pv[0]["root"]:
                        res = "/"
                    elif a.startswith(pv[0]["root"]):
                        res = a[len(pv[0]["root"]) :]
                    else:
                        res = "&" + a
                    if " " in res:
                        res = res.replace(" ", "\\ ")
                else:  # resolve path back to normal
                    if back == "":
                        res = ""
                    elif back in ["&/", "&"]:  # board root
                        res = "/"
                    elif back.startswith("&/"):
                        res = be.api.fs._collapse(back[1:])
                    elif back.startswith(pv[0]["root"]):
                        res = be.api.fs._collapse(back)  # already good
                    elif back[0] == "/":
                        # This is for absolute paths
                        res = pv[0]["root"]
                        if back != "/":
                            res += back
                        res = be.api.fs._collapse(res)
                    elif back[0] == "~":
                        res = hd
                        if back != "~":
                            res += back[1:]
                        res = be.api.fs._collapse(res)
                    elif back[0] == ".":
                        # Force dot-relative targets to canonical absolute paths.
                        cwd = vr("cwd", pid=0)
                        if cwd[1] is not None:
                            basee = pv[0]["root"] + cwd[1]
                        else:
                            basee = cwd[0]
                        res = be.api.fs._collapse(basee + "/" + back)
                    else:
                        res = back
                return res

            def base(path=".") -> str:
                """
                Base directory path finder.
                Finds which is the real directory given path.
                """
                old = be.api.fs.getcwd()
                true_root = path[0] == "&" or old == "/" or old == pv[0]["root"]
                res = ""
                try:
                    native = be.api.fs._nativize(be.api.fs.resolve(path))
                    vfs, pathv = be.api.fs._routed(native)
                    if vfs.isdir(pathv) == 1:
                        res = native
                except:
                    pass
                if not true_root:
                    if res.startswith(pv[0]["root"]):
                        res = res[len(pv[0]["root"]) :]
                        if not res:
                            res = "/"
                    elif res:
                        # Foreign escape (cwd outside the root bind): keep
                        # the &-form so the display stays unambiguous.
                        res = "&" + res
                elif res:
                    if res == pv[0]["root"]:
                        # Exact virtual root: display '/', matching resolve().
                        res = "/"
                    else:
                        res = "&" + res
                return res

            def isdir(dirr: str, rdir: str = None) -> int:
                """
                Checks if given item is file (returns 0) or directory (returns 1).
                Returns 2 if it doesn't exist.
                """
                res = 2
                while dirr.endswith("/") and (dirr != "/"):
                    dirr = dirr[:-1]
                if dirr == "":
                    return res
                if rdir is not None:
                    rnative = be.api.fs._nativize(be.api.fs.resolve(rdir))
                    if dirr[0] in ["/", "~", "&"] or dirr.startswith(pv[0]["root"]):
                        native = be.api.fs.resolve(dirr)
                    else:
                        native = be.api.fs._collapse(rnative + "/" + dirr)
                else:
                    native = be.api.fs._nativize(be.api.fs.resolve(dirr))
                vfs, pathv = be.api.fs._routed(native)
                return vfs.isdir(pathv)

            class open(object):
                """
                Beryllium standard api file operation function.
                To be used in the place of "with open()".
                """

                def __init__(self, fname, mod="r", ctx=None, *, strict=False):
                    self.fn = fname
                    self.mod = mod
                    self.strict = strict

                def __enter__(self):
                    try:
                        fname = be.api.fs.resolve(self.fn)
                        if "w" in self.mod or "a" in self.mod or "+" in self.mod:
                            if fname in be.code_cache:
                                be.code_cache.pop(fname)
                        fname = be.api.fs._nativize(fname)
                        vfs, pathv = be.api.fs._routed(fname)
                        self.file = vfs.open(pathv, self.mod)
                        return self.file
                    except (RuntimeError, OSError) as exc:
                        if self.strict:
                            if isinstance(exc, RuntimeError):
                                raise OSError(str(exc))
                            raise
                        self.file = None
                        return None

                def __exit__(self, typee, value, traceback):
                    if self.file is not None:
                        try:
                            self.file.flush()
                        except AttributeError:
                            pass
                        finally:
                            # close always runs: it releases the write window
                            self.file.close()
                            del self.file
                    del self.fn, self.mod

            def listdir(path=".") -> list:
                """
                Standard api list directory function.
                Supports all virtual storages.
                """
                rootp = pv[0]["root"]
                cwd = vr("cwd", pid=0)
                ncwd = cwd[0] if cwd[1] is None else rootp + cwd[1]
                nr = (not ncwd.startswith(rootp)) and not (
                    path.startswith(rootp)
                    or path.startswith("/")
                    or path.startswith("~")
                    or path.startswith("&")
                )
                try:
                    path = be.api.fs.resolve(be.api.fs.base(path))
                    if nr and path.startswith(rootp + "/"):
                        path = path[len(rootp) :]
                    # Bare-relative paths must join the kernel cwd, like the
                    # other facades; raw relative paths would hit VfsFat's
                    # native-relative ilistdir (frozen cwd) instead.
                    if path:
                        path = be.api.fs._nativize(path)
                except IndexError:
                    path = None
                res = []
                if path:
                    if path == pv[0]["root"] + "/dev":  # Device enumeration done here.
                        devs = list(be.devices.keys())
                        terms = list(pv[0]["consoles"].keys())
                        disks = list(pv[0]["mounts"].keys())
                        devs.sort()
                        terms.sort()
                        disks.sort()
                        for i in devs:
                            name = i
                            if name[-1].isdigit():
                                name += "_"
                            for j in be.devices[i]:
                                res.append(
                                    [
                                        name + str(j),
                                        "c",
                                        [7, 7, 7],
                                        0,
                                        time.localtime(),
                                        "root",
                                        "root",
                                    ]
                                )
                        for i in terms:
                            res.append(
                                [
                                    i,
                                    "c",
                                    [7, 7, 7],
                                    0,
                                    time.localtime(),
                                    "root",
                                    "root",
                                ]
                            )
                        for i in disks:
                            res.append(
                                [
                                    "blkdev" + str(i),
                                    "c",
                                    [7, 7, 7],
                                    0,
                                    time.localtime(),
                                    "root",
                                    "root",
                                ]
                            )
                    else:
                        vfs, pathv = be.api.fs._routed(path)
                        flash = vfs is vfs_flash
                        tmp = [i[0] for i in vfs.ilistdir(pathv)]
                        tmp.sort()
                        tmpath = (
                            path if path.startswith(pv[0]["root"]) else ("&" + path)
                        )
                        for i in tmp:
                            if flash:
                                typ = be.api.fs.isdir(tmpath + "/" + i)
                                if typ == 1:
                                    typ = "d"
                                elif typ == 0:
                                    typ = "f"
                                else:
                                    typ = "?"
                            else:
                                tvp = vfs.isdir(pathv + "/" + i)
                                if tvp == 1:
                                    typ = "d"
                                elif tvp == 0:
                                    typ = "f"
                                else:
                                    typ = "?"
                            stati = vfs.stat(pathv + "/" + i)
                            lt = time.localtime(946688400)
                            try:
                                lt = time.localtime(
                                    stati[9]
                                    + be.based.system_vars["TIMEZONE_OFFSET"] * 3600
                                )
                            except OverflowError:
                                pass
                            res.append(
                                [i, typ, [7, 7, 7], stati[6], lt, "root", "root"]
                            )
                            del stati
                else:
                    raise OSError("Could not traverse directory.")
                return res

            def mkdir(path: str) -> None:
                vfs, pathv = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(path))
                )
                vfs.mkdir(pathv)

            def rmdir(path: str) -> None:
                vfs, pathv = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(path))
                )
                vfs.rmdir(pathv)

            def remove(path: str) -> None:
                vfs, pathv = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(path))
                )
                vfs.remove(pathv)

            def rename(a: str, b: str) -> None:
                vfs1, pathv1 = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(a))
                )
                vfs2, pathv2 = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(b))
                )
                if vfs1 is not vfs2:
                    raise OSError("Cross-device rename")
                vfs1.rename(pathv1, pathv2)

            def statvfs(path: str):
                vfs, pathv = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(path))
                )
                return vfs.statvfs(pathv)

            def stat(path: str):
                vfs, pathv = be.api.fs._routed(
                    be.api.fs._nativize(be.api.fs.resolve(path))
                )
                return vfs.stat(pathv)

        def code_load(filename: str):
            prog = None
            filename = be.api.fs.resolve(filename)
            if filename in be.code_cache:
                prog, mtime = be.code_cache[filename]
                try:
                    st = be.api.fs.stat(filename)
                    changed = st[8] != mtime
                except OSError:
                    changed = True
                if changed:
                    # Modified or vanished since caching: recompile.
                    be.code_cache.pop(filename, None)
                    prog = None
            if prog is None:
                with be.api.fs.open(filename) as f:
                    if f is None:
                        raise OSError("Could not load code segment")
                    prog = f.read()
                prog = compile(prog, filename, "exec")
                try:
                    mtime = be.api.fs.stat(filename)[8]
                except OSError:
                    mtime = None
                if gc.mem_free() > 200_000:
                    be.code_cache[filename] = (prog, mtime)
                elif len(be.code_cache):
                    # We should clear the cache.
                    be.code_cache.clear()
            return prog

        def adv_input(whatever, _type=str):
            """
            Universal variable request
            Returns the variable's value in the specified type
            Parameters:
                whatever : The name of the variable
                _type : The type in which it should be returned
            Returns:
                The result of the variable in the type
                specified if found
                Otherwise, it returns the input
            """
            res = None
            if whatever.isdigit():
                res = int(whatever)
            elif whatever in be.based.user_vars:
                res = be.based.user_vars[whatever]
            elif whatever in be.based.system_vars:
                res = be.based.system_vars[whatever]
            elif whatever in be.io.sys_getters:
                res = be.io.sys_getters[whatever]()
            else:
                res = whatever
            return _type(res)

        def subscript(filen: str) -> None:
            """
            Run a file directly in an existing process.

            To be used as a child process of sorts, in order
            to further segment big files.

            Scope doesn't change.
            """
            prog = be.api.code_load(filen)
            gc.collect()
            try:
                exec(prog)
                del prog
                gc.collect()
            except KeyboardInterrupt:
                term.hold_stdout = False
                raise
            except Exception as err:
                be.based.process_failure(err)
            gc.collect()

        def console_connected() -> bool:
            for i in pv[0]["consoles"].keys():
                if i in vr("console_manual", pid=0):
                    continue
                if hasattr(pv[0]["consoles"][i], "connected"):
                    if pv[0]["consoles"][i].connected:
                        term.console = pv[0]["consoles"][i]
                        vr("console_active", i, pid=0)
                        return True
                else:
                    # Fallback to detect_size for console detection.
                    term.console = pv[0]["consoles"][i]
                    tmpd = term.detect_size()
                    if tmpd != False:
                        vr("console_active", i, pid=0)
                        term.console.reset_input_buffer()
                        return True
                    del tmpd
            return False

        def bcast(msg: str) -> None:
            for i in pv[0]["consoles"].keys():
                if i in vr("console_manual", pid=0):
                    continue
                pv[0]["consoles"][i].write(msg)

    class history:
        historyy = []
        nav = [0, 0, ""]
        sz = 50
        modified = False

        def load(filen: str) -> None:
            be.history.historyy = []
            with be.api.fs.open(filen, "r") as historyfile:
                if historyfile is not None:
                    for line in historyfile:
                        be.io.ledset(3)  # act
                        be.history.historyy.append(line.strip())
                        be.io.ledset(1)  # idle
                else:
                    try:
                        with be.api.fs.open(filen, "w") as historyfile:
                            pass
                    except RuntimeError:
                        be.based.error(4, filen)
            be.io.ledset(1)  # idle

        def appen(itemm: str) -> None:  # add to history, but don't save to file
            be.history.modified = True
            if (len(be.history.historyy) > 0 and itemm != be.history.gett(1)) or len(
                be.history.historyy
            ) == 0:
                if len(be.history.historyy) < be.history.sz:
                    be.history.historyy.append(itemm)
                elif len(be.history.historyy) == be.history.sz:
                    be.history.shift(itemm)
                else:
                    be.history.historyy = be.history.historyy[
                        -(be.history.sz - 1) :
                    ] + [itemm]

        def shift(itemm: str) -> None:
            be.history.historyy.reverse()
            be.history.historyy.pop()
            be.history.historyy.reverse()
            be.history.historyy.append(itemm)

        def save(filen: str) -> None:
            if not be.history.modified:
                return
            try:
                with be.api.fs.open(filen, "w") as historyfile:
                    if historyfile is None:
                        raise RuntimeError
                    for item in be.history.historyy:
                        historyfile.write(item + "\n")
            except (OSError, RuntimeError):
                be.based.error(7, filen)

        def clear(filen: str) -> None:
            try:
                # deletes all history, from ram and storage
                a = be.api.fs.open(filen, "r")
                a.close()
                with be.api.fs.open(filen, "w") as historyfile:
                    if historyfile is None:
                        raise RuntimeError
                    historyfile.flush()
                be.history.historyy.clear()
            except (OSError, RuntimeError):
                be.based.error(4, filen)

        def gett(
            whichh: str,
        ) -> str:  # get a specific history item, from loaded history
            obj = len(be.history.historyy) - whichh
            if obj < 0:
                raise IndexError
            return str(be.history.historyy[obj])

        def getall() -> None:  # write the whole history, numbered, line by line
            for index, item in enumerate(be.history.historyy):
                term.write(f"{index + 1}: {item}")

    class io:
        # Activity led
        led_setup = False
        ledtype = None

        def ledset(state) -> None:
            """
            Set the led to a state.
            state can be int with one of the predifined states,
            or a tuple like (10, 40, 255) for a custom color
            """
            if not be.io.led_setup:
                return
            be.devices[be.io.ledtype][0].value = state

        def getled():
            if not be.io.led_setup:
                return None
            return be.devices[be.io.ledtype][0].value

        def get_static_file(filename: str, m: str = "rb"):
            try:
                with open(filename, m) as f:
                    b = None
                    while b is None or len(b) == 2048:
                        b = f.read(2048)
                        yield b
            except OSError:
                yield f"Error: File '{filename}' Not Found"

        sys_getters = {
            "sdcard": lambda: str(vr("sdcard_fs", pid=0)),
            "uptime": lambda: str("%.5f" % (vr("uptimee", pid=0) + time.monotonic())),
            "temperature": lambda: str("%.2f" % cpu.temperature),
            "memory": lambda: str(gc.mem_free()),
            "implementation": lambda: implementation.name,
            "implementation_version": lambda: be.based.system_vars["IMPLEMENTATION"],
            "frequency": lambda: str(cpu.frequency),
            "voltage": lambda: str(cpu.voltage),
        }

    class based:
        silent = False
        olddir = None
        pled = False  # persistent led state for nested exec
        # True while shell()'s segment loop owns run()/_capture_run.
        _in_driver = False
        alias_dict = {}

        user_vars = {
            "history-file": "/home/board/.history",
            "history-size": "10",
            "return": "0",
            "PSA": "1",
            "PS1": "{white_t}[{cyan_t}{user}{white_t}@{cyan_t}{hostname}{white_t} | {yellow_t}{path}{white_t}]{blue_t}> {endc}",
            "PS2": "{white_t}{path_short} {bang} {endc}",
        }

        from os import uname
        from board import board_id

        system_vars = {
            "OS": "Beryllium",
            "SHELL": "Based",
            "USER": "root",
            "SECURITY": "off",
            "INIT": "normal",
            "HOSTNAME": "beryllium",
            "TERM": "xterm-256color",
            "LANG": "en_GB.UTF-8",
            "BOARD": board_id,
            "IMPLEMENTATION": ".".join(map(str, list(implementation.version)[:3])),
            "IMPLEMENTATION_RAW": uname()[3][: uname()[3].find(" on ")],
            "IMPLEMENTATION_DATE": uname()[3][uname()[3].rfind(" ") + 1 :],
            "TIMEZONE_OFFSET": 0,
        }
        del uname, board_id

        def get_internal() -> list:
            intlist = dir(be.based.command)
            intlist.remove("__module__")
            intlist.remove("__qualname__")
            intlist.remove("__dict__")
            intlist.remove("__name__")  # these cannot be iterated over
            for item in intlist:
                if item.startswith("_"):
                    intlist.remove(item)
            return intlist

        def get_bins() -> list:
            try:
                return [
                    dirr[:-4]
                    for dirr in listdir(pv[0]["root"] + "/bin")
                    if dirr.endswith(".lja") and not dirr.startswith(".")
                ]
            except OSError:  # Yea no root, we cope
                return []

        def error(wh=3, f=None, prefix=f"{colors.magenta_t}Based{colors.endc}") -> None:
            """
            The different errors used by the based shell.
            CODE:
                be.based.error([number])
                where [number] is one of the error below
            """
            be.io.ledset(5)  # error
            time.sleep(0.1)
            errs = {
                1: "Syntax Error",
                2: "Input Error",
                3: "Error",
                4: f'"{f}": No such file or directory',
                5: "Network unavailable",
                6: "Display not attached",
                7: "Filesystem unwritable, board in developer mode",
                8: "Missing files",
                9: "Missing arguments",
                10: "File exists",
                11: "Not enough system memory",
                12: "Based: Error, variable already used",
                14: "Is a file",
                15: "Is a directory",
                16: "Directory not empty",
                17: "Not a directory",
                18: "Not a file",
                19: "Not a device",
                20: "Unhandled exception:\n",
            }
            term.write(f"{prefix}: {errs[wh]}")
            if wh == 20:
                for i in f:
                    term.write(i)
            be.io.ledset(1)

        def process_failure(err) -> None:
            # Report a process failure properly. Pass an exception.
            namee = pvd[get_pid()][0]
            pid = get_pid()
            ownd = pvd[get_pid()][2]
            gc.collect()
            gc.collect()
            term.hold_stdout = False
            term.write(
                f"Process {namee} Failure:\n"
                + (17 + len(namee)) * "="
                + f"\n\nProcess ID (PID): {pid}\n"
                + f"Process Name: {namee}\n"
                + f"Process Owner: {ownd}\n"
                + "\nError Details:"
            )
            erl = format_exception(err)
            for i in erl:
                term.write(i)
            term.write(
                "If you plan on opening a Github issue, "
                + "please provide this information along with the program.\n"
            )
            if (  # Restore dir
                be.based.olddir is not None
            ) and be.based.olddir != be.api.fs.cwd_path():
                be.api.fs.chdir(be.based.olddir)
            gc.collect()
            gc.collect()

        def getPS() -> str:
            cPS = be.api.getvar("PSA")
            res = be.api.getvar("PS" + cPS)
            del cPS
            for i in [["{user}", "USER"], ["{hostname}", "HOSTNAME"]]:
                res = res.replace(i[0], be.api.getvar(i[1]))
            cwdp = be.api.fs.resolve()
            res = res.replace("{path}", cwdp)
            if "{path_short}" in res:
                if cwdp != "&/":
                    cwds = cwdp[cwdp.rfind("/") :]
                else:
                    cwds = "&"
                if len(cwds) - 1:
                    cwds = cwds.replace("/", "")
                res = res.replace("{path_short}", cwds)
            for i in [
                "{underline}",
                "{bold}",
                "{endc}",
                "{black_t}",
                "{red_t}",
                "{green_t}",
                "{yellow_t}",
                "{blue_t}",
                "{magenta_t}",
                "{cyan_t}",
                "{white_t}",
            ]:
                res = res.replace(i, getattr(colors, i[1:-1]))
            res = res.replace("{bang}", "#" if be.api.getvar("USER") == "root" else "$")
            return res

        def autorun() -> int:
            launch_process("autorun")
            be.io.ledset(3)  # act

            be.based.system_vars["VERSION"] = pv[0]["Version"]

            term.write(
                "\nWelcome to Beryllium OS Micro {}!\n\n".format(
                    be.based.system_vars["VERSION"]
                ),
                end="",
            )

            # Validate root exists
            if vfs_flash.isdir(pv[0]["root"]) != 1:
                systemprints(
                    4,
                    "RootValidityCheck",
                    "Cannot continue, you are on your own.",
                )
                term.hold_stdout = False
                term.flush_writes()
                return 1  # Abandon with EMERG

            be.io.ledset(1)  # idle

            vr("Exit_code", 0, 0)
            be.io.ledset(3)  # act
            systemprints(2, "Running init")
            try:
                be.io.ledset(3)  # act
                be.based.command.exec(pv[0]["root"] + "/boot/Init.lja")
                systemprints(1, "Boot complete")
            except KeyboardInterrupt:
                pv[0]["Break"] = False
                systemprints(3, "Init interrupted")
            except OSError:
                systemprints(3, "Init failed")
            systemprints(2, "History load")
            be.history.load(be.based.user_vars["history-file"])
            try:
                be.history.sz = int(be.based.user_vars["history-size"])
            except:
                pass
            systemprints(1, "History load")
            be.io.ledset(1)  # idle
            while not pv[0]["Exit"]:
                try:
                    try:
                        be.based.shell()
                    except KeyboardInterrupt:
                        pass
                except KeyboardInterrupt:
                    pass
            be.deinit_consoles()
            return pv[0]["Exit_code"]

        class command:
            def exec(inpt: str) -> None:
                vr("inpt", inpt.split(" "))

                if vr("inpt")[0] == "exec":
                    vr("inpt", vr("inpt")[1:])
                script_path = vr("inpt")[0]
                frames = []
                invalid = None
                stopped = False
                try:
                    with be.api.fs.open(script_path, "r") as filee:
                        if filee is None:
                            be.based.error(4, script_path)
                            be.api.setvar("return", "1")
                            return
                        while True:
                            linee = filee.readline()
                            if not linee:
                                break
                            if pv[0]["Exit"] or be.chkbreak():
                                stopped = True
                                break
                            linee = linee.strip()
                            if not linee or linee.startswith("#"):
                                continue
                            first = linee.split(None, 1)[0]
                            if frames and frames[-1][3] == 0 and first != "then":
                                invalid = "expected then"
                                break
                            active = frames[-1][2] if frames else True
                            if first == "if":
                                condition = linee[2:].strip()
                                if not condition or (
                                    ";" in condition
                                    and len(be.based.parse_pipes(condition)) > 1  # type: ignore[reportArgumentType]
                                ):
                                    invalid = "if requires a condition; inline blocks are unsupported"
                                    break
                                if len(frames) >= 8:
                                    invalid = "if nesting exceeds 8 levels"
                                    break
                                parent_active = active
                                selected = False
                                if parent_active:
                                    be.api.setvar("return", None)
                                    be.based.run(condition)
                                    status = be.api.getvar("return")
                                    if pv[0]["Break"]:
                                        pv[0]["Break"] = False
                                        stopped = True
                                        be.api.setvar("return", "1")
                                        break
                                    selected = status is None or str(status) in (
                                        "",
                                        "0",
                                    )
                                frames.append(
                                    [parent_active, selected, selected, 0, False]
                                )
                                continue
                            if first == "then":
                                if linee != "then" or not frames or frames[-1][3] != 0:
                                    invalid = "unexpected or malformed then"
                                    break
                                frame = frames[-1]
                                frame[3] = 1
                                continue
                            if first == "elif":
                                if not frames or frames[-1][3] != 1 or frames[-1][4]:
                                    invalid = "unexpected elif"
                                    break
                                condition = linee[4:].strip()
                                if not condition or (
                                    ";" in condition
                                    and len(be.based.parse_pipes(condition)) > 1  # type: ignore[reportArgumentType]
                                ):
                                    invalid = "elif requires a condition; inline blocks are unsupported"
                                    break
                                frame = frames[-1]
                                selected = False
                                if frame[0] and not frame[1]:
                                    be.api.setvar("return", None)
                                    be.based.run(condition)
                                    status = be.api.getvar("return")
                                    if pv[0]["Break"]:
                                        pv[0]["Break"] = False
                                        stopped = True
                                        be.api.setvar("return", "1")
                                        break
                                    selected = status is None or str(status) in (
                                        "",
                                        "0",
                                    )
                                frame[1] = frame[1] or selected
                                frame[2] = frame[0] and frame[1] and selected
                                frame[3] = 0
                                continue
                            if first == "else":
                                if (
                                    linee != "else"
                                    or not frames
                                    or frames[-1][3] != 1
                                    or frames[-1][4]
                                ):
                                    invalid = "unexpected or malformed else"
                                    break
                                frame = frames[-1]
                                frame[4] = True
                                frame[2] = frame[0] and not frame[1]
                                frame[1] = True
                                continue
                            if first == "fi":
                                if linee != "fi" or not frames or frames[-1][3] != 1:
                                    invalid = "unexpected or malformed fi"
                                    break
                                frames.pop()
                                continue
                            if first in ("while", "for", "do", "done"):
                                invalid = "unsupported block keyword: " + first
                                break
                            if active:
                                be.based.run(linee)
                    if not stopped and invalid is None and frames:
                        invalid = "unterminated if block"
                    if invalid is not None:
                        term.write("Based: " + invalid)
                        be.api.setvar("return", "1")
                except OSError:
                    be.based.error(4, script_path)
                    be.api.setvar("return", "1")
                finally:
                    try:
                        if (be.based.olddir is not None) and be.based.olddir != (
                            be.api.fs.cwd_path()
                        ):
                            be.api.fs.chdir(be.based.olddir)
                    except OSError:
                        be.based.error(4, script_path)
                        be.api.setvar("return", "1")

            def var(inpt: str):  # variables setter / editor
                valid = True
                inpt = inpt.split(" ")
                if inpt[0] == "var":  # check if the var is passed and trim it
                    temp = inpt
                    inpt = []
                    for i in range(len(temp) - 1):
                        inpt.append(temp[i + 1])
                try:
                    # basic checks, if any of this fails, quit
                    if (
                        "gpiochip" in be.devices
                        and not inpt[0].startswith("gp#")
                        and (inpt[0][3:] in be.devices["gpiochip"][0].pins)
                    ):
                        for chh in inpt[0]:
                            if not (chh.islower() or chh.isupper() or chh == "-"):
                                valid = False
                                term.write("Invalid parameters")
                                break
                    if inpt[1] != "=" or not (
                        inpt[2].startswith('"')
                        or inpt[2].isdigit()
                        or inpt[2].startswith("/")
                        or inpt[2].startswith("gp#")
                        or inpt[2].startswith("adc#")
                        or inpt[2].startswith("adcv#")
                        or inpt[2] in vr("digitalio_store", pid=0)
                    ):
                        valid = False
                    if valid:
                        new_var = ""
                        if inpt[2].startswith('"'):
                            countt = len(inpt)
                            if inpt[2].endswith('"'):
                                new_var = str(inpt[2])[1:-1]
                            elif (countt > 3) and (inpt[countt - 1].endswith('"')):
                                new_var += str(inpt[2])[1:] + " "
                                for i in range(3, countt - 1):
                                    new_var += inpt[i] + " "
                                new_var += str(inpt[countt - 1])[:-1]
                            else:
                                be.based.error(1)
                                valid = False
                        elif inpt[2].startswith("gp#"):  # gpio read
                            pin_name = inpt[2][3:]
                            if be.devices["gpiochip"][0].is_free(pin_name):
                                tmp_gpio = be.devices["gpiochip"][0].input(pin_name)
                                new_var += str(tmp_gpio.value)
                                tmp_gpio.deinit()
                        elif inpt[2].startswith("adc#"):  # adc read
                            pin_name = inpt[2][4:]
                            tmp_gpio = None
                            if pin_name in pv[0]["analogio_store"]:
                                tmp_gpio = pv[0]["analogio_store"][pin_name]
                            elif be.devices["gpiochip"][0].is_free(pin_name):
                                tmp_gpio = be.devices["gpiochip"][0].adc(pin_name)
                            if tmp_gpio is not None:  # ADC2 may fail on ESP32
                                new_var += str(tmp_gpio.value)
                                if pin_name not in pv[0]["analogio_store"]:
                                    tmp_gpio.deinit()
                        elif inpt[2].startswith("adcv#"):  # adc voltage read
                            pin_name = inpt[2][5:]
                            tmp_gpio = None
                            if pin_name in pv[0]["analogio_store"]:
                                tmp_gpio = pv[0]["analogio_store"][pin_name]
                            elif be.devices["gpiochip"][0].is_free(pin_name):
                                tmp_gpio = be.devices["gpiochip"][0].adc(pin_name)
                            if tmp_gpio is not None:  # ADC2 may fail on ESP32
                                new_var += str(tmp_gpio.value * (3.3 / 65535))
                                if pin_name not in pv[0]["analogio_store"]:
                                    tmp_gpio.deinit()
                        else:
                            new_var += str(inpt[2])
                    if valid:  # now do the actual set
                        if inpt[0] in be.based.system_vars:
                            if not (be.based.system_vars["SECURITY"] == "on"):
                                be.based.system_vars[inpt[0]] = new_var
                            else:
                                term.write(
                                    colors.error
                                    + "Cannot edit system variables, security is enabled."
                                    + colors.endc
                                )
                        elif inpt[0].startswith("gp#"):
                            pin_name = inpt[0][3:]
                            if pin_name not in pv[0]["digitalio_store"]:
                                if be.devices["gpiochip"][0].is_free(pin_name):
                                    pv[0]["digitalio_store"][pin_name] = be.devices[
                                        "gpiochip"
                                    ][0].output(pin_name)
                                else:
                                    term.write("GPIO " + pin_name + " not available")
                                    new_var = "a"
                                if new_var.isdigit():
                                    pv[0]["digitalio_store"][pin_name].value = int(
                                        new_var
                                    )
                                else:
                                    term.write("Value not an interger")
                        elif (
                            inpt[0] == be.api.adv_input(inpt[0], str)
                            or inpt[0] in be.based.user_vars
                        ):
                            be.based.user_vars[inpt[0]] = new_var
                except IndexError:
                    be.based.error(1)

            def unset(inpt: str) -> None:  # del variables
                inpt = inpt.split(" ")
                if len(inpt):
                    a = inpt[0]
                    if a == be.api.adv_input(a, str) and (
                        a.startswith("gp#") and (a[3:] not in pv[0]["digitalio_store"])
                    ):
                        be.based.error(2)
                    else:
                        if a.startswith("gp#") and (
                            a[3:] in vr("digitalio_store", pid=0)
                        ):
                            pv[0]["digitalio_store"][a[3:]].deinit()
                            del pv[0]["digitalio_store"][a[3:]]
                        elif a in be.based.system_vars:
                            if not (be.based.system_vars["SECURITY"] == "on"):
                                del be.based.system_vars[a]
                            else:
                                term.write(
                                    colors.error
                                    + "Cannot edit system variables, security is enabled."
                                    + colors.endc
                                )
                        elif a in be.based.user_vars:
                            del be.based.user_vars[a]
                        else:
                            raise IndexError
                else:
                    be.based.error(1)

            def history(inpt):  # history frontend
                inpt = inpt.split(" ")
                if inpt[0] == "":
                    be.history.getall()
                elif inpt[0] == "clear":
                    be.history.clear(be.based.user_vars["history-file"])
                elif inpt[0] == "load":
                    be.history.load(be.based.user_vars["history-file"])
                    if "history-size" in be.based.user_vars:
                        be.history.sz = int(be.based.user_vars["history-size"])
                elif inpt[0] == "save":
                    be.history.save(be.based.user_vars["history-file"])
                else:
                    term.write(f"{colors.magenta_t}Based{colors.endc}: Invalid option")

            def pexec(inpt):  # Python exec
                launch_process("pexec")
                inpt = compile(inpt, "pexec", "exec")
                gc.collect()
                try:
                    exec(inpt)
                except KeyboardInterrupt:
                    try:
                        if (be.based.olddir is not None) and (
                            be.based.olddir != be.api.fs.cwd_path()
                        ):
                            be.api.fs.chdir(be.based.olddir)
                    except OSError:
                        pass
                    finally:
                        end_process()
                    pv[0]["Break"] = False
                    be.api.setvar("return", "1")
                    raise
                except Exception as err:
                    be.based.process_failure(err)
                end_process()

            def fpexec(inpt):  # Python script exec
                fpargs = []
                inpt = inpt.split(" ")
                offs = 0
                if inpt[0] == "fpexec":
                    offs += 1
                try:
                    while inpt[offs].startswith("-"):
                        fpargs += list(inpt[offs][1:])
                        offs += 1
                except IndexError:
                    be.based.error(9)
                    be.api.setvar("return", "1")
                    return

                try:
                    prog = be.api.code_load(inpt[offs])
                    if prog is None:
                        be.api.setvar("return", "1")
                        return
                except OSError:
                    be.based.error(4, inpt[offs])
                    be.api.setvar("return", "1")
                    return
                launch_process(be.api.fs.resolve(inpt[offs]))
                del inpt

                try:
                    if not ("t" in fpargs or "l" in fpargs):
                        del fpargs
                        gc.collect()
                        exec(prog)
                    elif "i" in fpargs:
                        del fpargs
                        gc.collect()
                        exec(prog, {}, {})
                    elif "l" in fpargs:
                        del fpargs
                        gc.collect()
                        exec(prog, locals())
                except KeyboardInterrupt:
                    term.hold_stdout = False
                    pv[0]["Break"] = False
                    be.api.setvar("return", "1")
                    try:
                        if (be.based.olddir is not None) and (
                            be.based.olddir != be.api.fs.cwd_path()
                        ):
                            be.api.fs.chdir(be.based.olddir)
                    except OSError:
                        pass
                    finally:
                        end_process()
                    raise
                except Exception as err:
                    be.based.process_failure(err)
                gc.collect()
                end_process()

        def lex(inpt: str) -> list:
            """
            Quote-aware tokenizer for full command lines.
            Words are split on unquoted spaces. Single quotes protect
            everything (no escapes inside). Double quotes protect
            everything but backslash escapes. Backslash escapes the next
            character anywhere outside single quotes. Quote characters
            themselves are dropped.
            """
            return [word for word, _ in be.based._lex_scan(inpt)]

        def _lex_scan(inpt: str) -> list:
            # -> [(word, quoted)]; quoted marks tokens built via quotes or
            # escapes: they must never be parsed as options by xarg
            out = []
            buf = ""
            quoted = False
            open_ = False  # token started; tracks explicitly empty tokens
            esc = sq = dq = False
            for c in inpt:
                if esc:
                    buf += c
                    esc = False
                    quoted = True
                    open_ = True
                elif c == "\\" and not sq:
                    esc = True
                    quoted = True
                    open_ = True
                elif c == "'":
                    if dq:
                        buf += c
                    else:
                        sq = not sq
                        quoted = True
                        open_ = True
                elif c == '"':
                    if sq:
                        buf += c
                    else:
                        dq = not dq
                        quoted = True
                        open_ = True
                elif c == " ":
                    if sq or dq:
                        buf += c
                        quoted = True
                        open_ = True
                    elif open_:
                        out.append((buf, quoted))
                        buf = ""
                        quoted = False
                        open_ = False
                else:
                    buf += c
                    open_ = True
            if open_:
                out.append((buf, quoted))
            return out

        def parse_pipes(inpt: str):
            """
            Split a line into pipeline segments outside of quotes.

            Unquoted operators: "&&", "||", "|" and ";" (the latter two
            also "silently" terminate a segment). Redirections ">", ">>"
            and "<" are lifted out of their segment together with the raw
            (still quoted) path word that follows them.

            Returns a list of segment dicts:
                {"cmd": segment text with quotes intact,
                 "redirs": [[op, raw_path_word], ...] in order,
                 "join": operator that preceded this segment, ";" for the
                     first one, "|" if it is fed by the previous segment's
                     output through the "in" user-variable data channel}

            Segments stay raw: re-lex them with lex()/_lex_scan
            downstream. This is only consumed by be.based.shell().
            """
            segs = []
            seg = ""
            redirs = []
            join = ";"
            esc = sq = dq = False
            mode = 0  # 0 command text, 1 after redirect op, 2 path word
            path = ""
            n = len(inpt)
            i = 0
            while i < n:
                c = inpt[i]
                nxt = inpt[i + 1 : i + 2]
                if esc:
                    esc = False
                    if mode:
                        path += c
                    else:
                        seg += c
                elif c == "\\" and not sq:
                    esc = True
                    if mode:
                        path += c
                    else:
                        seg += c
                elif c == "'" and not dq:
                    sq = not sq
                    if mode == 1:
                        mode = 2
                    if mode == 2:
                        path += c
                    else:
                        seg += c
                elif c == '"' and not sq:
                    dq = not dq
                    if mode == 1:
                        mode = 2
                    if mode == 2:
                        path += c
                    else:
                        seg += c
                elif sq or dq:
                    if mode == 2:
                        path += c
                    else:
                        seg += c
                elif c in " \t":
                    if mode == 2:
                        redirs[-1][1] = path
                        path = ""
                        mode = 0
                        seg += c
                    elif mode == 1:
                        pass
                    else:
                        seg += c
                elif mode == 2:
                    if c in "&|;<>":
                        # Operator ends the path word; re-dispatch it.
                        redirs[-1][1] = path
                        path = ""
                        mode = 0
                        continue
                    path += c
                elif mode == 1:
                    mode = 2
                    path += c
                elif c == ">" and nxt == ">":
                    redirs.append([">>", ""])
                    mode = 1
                    i += 1
                elif c == ">":
                    redirs.append([">", ""])
                    mode = 1
                elif c == "<":
                    redirs.append(["<", ""])
                    mode = 1
                elif c == "|" and nxt == "|":
                    segs.append({"cmd": seg.strip(), "redirs": redirs, "join": join})
                    seg = ""
                    redirs = []
                    join = "||"
                    i += 1
                elif c == "&" and nxt == "&":
                    segs.append({"cmd": seg.strip(), "redirs": redirs, "join": join})
                    seg = ""
                    redirs = []
                    join = "&&"
                    i += 1
                elif c == "|":
                    segs.append({"cmd": seg.strip(), "redirs": redirs, "join": join})
                    seg = ""
                    redirs = []
                    join = "|"
                elif c == ";":
                    segs.append({"cmd": seg.strip(), "redirs": redirs, "join": join})
                    seg = ""
                    redirs = []
                    join = ";"
                else:
                    seg += c
                i += 1
            if mode == 2:
                redirs[-1][1] = path
            segs.append({"cmd": seg.strip(), "redirs": redirs, "join": join})
            return segs

        def _redir_write(rawpath, data, mod) -> None:
            # Write captured stdout to a file for ">" and ">>"
            wds = be.based._lex_scan(rawpath)
            if not len(wds):
                return
            with be.api.fs.open(wds[0][0], mod) as f:
                if f:
                    f.write(data)
                else:
                    be.based.error(7)

        def _capture_run(executable, argv=None) -> str:
            """
            Run a command with term.write/term.nwrite captured into a
            bounded buffer instead of the console, and with
            be.based.silent set. Returns the captured text, capped at
            2048 bytes (truncated, with a dmesg note on overflow).
            """
            buf = []
            oldw, oldn, oldsilent = term.write, term.nwrite, be.based.silent
            # Cap enforced DURING capture so RAM is bounded by the
            # cap + epsilon regardless of output size, not only after
            # the join.
            total = 0

            def capw(strr=None, end="\n"):
                nonlocal total
                if total < 2048:
                    # Slice to remaining headroom BEFORE adding the end
                    # terminator, so one huge call cannot balloon the
                    # buffer past the cap.
                    s = (strr if strr is not None else "")[: 2048 - total] + end
                    buf.append(s)
                    total += len(s)

            def capn(strr=None):
                nonlocal total
                if total < 2048:
                    s = (strr if strr is not None else "")[: 2048 - total]
                    buf.append(s)
                    total += len(s)

            try:
                term.write = capw
                term.nwrite = capn
                be.based.silent = True
                be.based._in_driver = True
                be.based.run(executable, argv)
            finally:
                term.write, term.nwrite = oldw, oldn
                be.based.silent = oldsilent
                be.based._in_driver = False
            data = "".join(buf)
            del buf
            if total > 2048:
                data = data[:2048]
                dmtex("based: stdout capture truncated at 2048 bytes")
            return data

        def run(executable, argv=None) -> None:
            """
            Runs any single command given as a raw string (the public
            contract used by .lja scripts re-entering run line by line).
            Empty, whitespace-only and comment segments are ignored.
            A segment's stdin is the "in" user variable when fed by
            parse_pipes joins or "<", readable with xarg as any other
            var. Runs not driven by shell()'s segment loop (scripts,
            nested runs) print-and-clear an unconsumed $out themselves;
            shell()'s driver consumes it instead.
            """

            # _in_driver is READ here, never cleared: the flag must stay
            # sticky for the whole driver segment (shell() resets it after
            # the segment). Clearing it at entry made every inner
            # run("fpexec ...") believe it was script-context and fire its
            # print-and-clear tail, eating $out before the driver handoff.
            indrv = getattr(be.based, "_in_driver", False)
            ledmine = False  # ownership of led
            oldled = None
            if not be.based.pled:
                be.based.pled = True
                be.io.ledset(3)
                ledmine = True
            else:
                oldled = be.io.getled()
                be.io.ledset(3)

            if isinstance(argv, list):
                argv = " ".join(argv)
            elif argv is None:
                splitt = executable.split(" ")
                if len(splitt) > 1:
                    executable = splitt[0]
                    argv = " ".join(splitt[1:])
                del splitt

            if executable in be.based.alias_dict.keys():
                executable = be.based.alias_dict[executable]
                splitt = executable.split(" ")
                if len(splitt) > 1:
                    executable = splitt[0]
                    if argv is None:
                        argv = " ".join(splitt[1:])
                    else:
                        argv += " " + " ".join(splitt[1:])
                del splitt

            bins = be.based.get_bins()
            ints = be.based.get_internal()
            inbins = executable in bins
            inints = executable in ints
            del bins, ints
            gc.collect()

            if (executable == "") or executable.isspace() or executable.startswith("#"):
                pass
            elif inbins:  # external commands
                bckargj = (
                    ""
                    if "argj" not in be.based.user_vars
                    else be.based.user_vars["argj"]
                )
                be.api.setvar(
                    "argj", executable + ("" if argv is None else (" " + argv))
                )
                try:
                    be.based.command.exec(
                        pv[0]["root"] + "/bin/" + executable + ".lja "
                    )
                except KeyboardInterrupt:
                    be.api.setvar("argj", bckargj)
                    if ledmine:
                        be.based.pled = False
                        be.io.ledset(1)
                    else:
                        be.io.ledset(oldled)
                    raise
                be.api.setvar("argj", bckargj)
                del bckargj
            elif inints:  # internal commands
                try:
                    if argv is None:
                        exec(f'be.based.command.{executable}("")')
                    else:
                        exec(
                            "be.based.command."
                            + executable
                            + "('"
                            + argv.replace("'", "\\'")
                            + "')"
                        )
                except KeyboardInterrupt:
                    if ledmine:
                        be.based.pled = False
                        be.io.ledset(1)
                    else:
                        be.io.ledset(oldled)
                    raise
            elif argv is not None and argv.startswith("="):  # variable operation
                be.based.command.var(executable + " " + argv)
            else:  # error
                term.write(
                    f"{colors.magenta_t}Based{colors.endc}: '{executable}': command not found"
                )
                be.based.user_vars["return"] = "1"

            if ledmine:
                be.based.pled = False
                be.io.ledset(1)
            else:
                be.io.ledset(oldled)

            outv = be.api.getvar("out")
            if not indrv and outv is not None:
                # Print on consume for runs outside shell()'s driver;
                # the driver owns and clears the channels otherwise.
                term.nwrite(outv if isinstance(outv, str) else str(outv))
                be.api.setvar("in", None)
                be.api.setvar("out", None)

            gc.collect()

        def shell(led: bool = True, nalias: bool = False) -> int:
            """
            The interactive main shell.

            Each line is split by parse_pipes() into segment dicts
            ({"cmd", "redirs", "join"}), run left-to-right honoring
            "&&" (skip on failure), "||" (skip on success), "|" and ";"
            with the user-variable data channels: before each segment
            the driver clears $out and $return; the command may set $out
            (its explicit data output) and $return (its exit code).
            Whatever $out holds then moves to $in (overwriting) for the
            next segment whatever the join, and $out is cleared; $in is
            also fed by "<" (2048-byte cap) and cleared at end of line
            together with $out, while $return stays as the line's final
            exit code. Unconsumed $out (no following segment, no
            redirect) is written by the driver verbatim, no newline
            added. Redirects ">", ">>" write $out when set, else
            captured stdout (2048-byte cap), via be.api.fs.open. Only
            small computed data belongs in $out: unbounded outputs (cat
            of a file, ls, dmesg) stream straight to the terminal and
            never set it. No stderr redirection: there is no "2>" and no
            fd redirections -- stdin is a channel ($in), stderr is
            error-reporting (process failure), not a file.
            """
            # The interactive main shell

            launch_process("based", resume=True)  # Preserve shell data.
            stored_pid = get_pid()
            term.hold_stdout = False

            if not term.enabled:
                be.io.ledset(4)  # waiting for serial
                term.start()
                be.io.ledset(1)  # idle
                term.trigger_dict = {
                    "enter": 0,
                    "ctrlC": 1,
                    "ctrlD": 2,
                    "ctrlL": 13,
                    "tab": 3,
                    "up": 4,
                    "down": 7,
                    "pgup": 11,
                    "pgdw": 12,
                    "overflow": 14,
                    "rest": "stack",
                    "rest_a": "common",
                    "echo": "common",
                    "idle": 20,
                }

            if "trigger_dict_bck" not in pv[get_pid()].keys():  # First run
                # Backup jcurses key config in case apps modify it.
                vr("trigger_dict_bck", term.trigger_dict.copy())
                pvd[get_pid()][1] = True  # Do not wipe process storage

            if (
                "based_hist" in pv[get_pid()].keys()
                and vr("based_hist_sz") != be.history.historyy
            ):
                be.history.sz = vr("based_hist_sz")
                be.history.historyy = vr("based_hist").copy()
            be.history.nav = [0, 0, ""]

            command_input = None
            if not pv[0]["Exit"]:
                if term.trigger_dict != vr("trigger_dict_bck"):
                    # Restore jcurses key config
                    term.trigger_dict = vr("trigger_dict_bck").copy()

                def compl_show(cands):
                    # bash-style column display for completion candidates
                    if be.compl_width is None:
                        width = 80
                        try:
                            sz = term.detect_size()
                            # Guard against bogus ESC-query replies.
                            if sz and 20 <= sz[1] <= 400:
                                width = sz[1]
                        except:
                            pass
                        be.compl_width = width
                    width = be.compl_width
                    longest = 0
                    for i in cands:
                        if len(i) > longest:
                            longest = len(i)
                    if not cands:
                        return
                    percol = max(1, width // (longest + 2))
                    rows = (len(cands) + percol - 1) // percol
                    # bash lists column-major (down each column, then across)
                    for r in range(rows):
                        line = "    "
                        for c in range(percol):
                            idx = c * rows + r
                            if idx < len(cands):
                                i = cands[idx]
                                # CP str has no ljust/rjust; pad manually.
                                line += i + " " * (longest + 2 - len(i))
                        term.write(line)
                    del line, r, c, idx

                while ((command_input == None) or (command_input == "\n")) and not pv[
                    0
                ]["Exit"]:
                    term.trigger_dict["prefix"] = be.based.getPS()
                    if term.trigger_dict != vr("trigger_dict_bck"):
                        # Update backup
                        vr("trigger_dict_bck", term.trigger_dict.copy())
                    command_input = None
                    while (command_input in [None, ""]) and not pv[0]["Exit"]:
                        term.program()
                        if term.buf[0] is 0:  # enter
                            be.history.nav[0] = 0
                            command_input = term.buf[1]
                            term.buf[1] = ""
                            term.focus = 0
                            term.write()
                        elif term.buf[0] is 1:
                            be.io.ledset(2)  # keyact
                            term.write("^C")
                            term.buf[1] = ""
                            term.focus = 0
                            term.clear_line()
                            be.io.ledset(1)  # idle
                        elif term.buf[0] is 2:
                            be.io.ledset(2)  # keyact
                            try:
                                term.write("^D")
                            except:
                                pass
                            be.based.command.fpexec(pv[0]["root"] + "/bin/exit.py")
                            break
                        elif term.buf[0] is 3:  # tab key
                            if len(term.buf[1]):
                                be.io.ledset(2)  # keyact
                                tofind = term.buf[1]  # made into var for speed reasons
                                candidates = []
                                dirpart = ""
                                slicedd = tofind.split()
                                lent = len(slicedd)
                                if (
                                    lent > 1
                                    or "/" in slicedd[-1]
                                    or slicedd[-1] in ("&", "~")
                                ):
                                    # Suggesting files, possibly cross-directory:
                                    # complete against the last token's directory.
                                    tofind = slicedd[-1]
                                    dirpart = ""
                                    files = []
                                    if tofind in ("&", "~"):
                                        # Bare root forms complete to their
                                        # directory form ("&" -> "&/").
                                        candidates = [tofind + "/"]
                                        tofind = ""
                                        files = None
                                    elif "/" in tofind:
                                        sl = tofind.rfind("/")
                                        dirpart = tofind[: sl + 1]
                                        tofind = tofind[sl + 1 :]
                                        try:
                                            # Pass the shell form through:
                                            # fs.listdir resolves each world
                                            # ("/" virtual, "&/" native)
                                            # correctly on its own.
                                            if be.api.fs.isdir(dirpart) == 1:
                                                files = be.api.fs.listdir(dirpart)
                                        except (OSError, IndexError):
                                            pass
                                    else:
                                        files = be.api.fs.listdir()
                                    if files is not None:
                                        for i in files:
                                            if i[0].startswith(tofind):
                                                candidates.append(dirpart + i[0])
                                else:  # suggesting bins
                                    bins = be.based.get_bins()
                                    ints = be.based.get_internal()
                                    for i in [ints, bins]:
                                        for j in i:
                                            if j.startswith(tofind):
                                                candidates.append(j)
                                candidates = sorted(set(candidates))
                                if 1 < len(candidates) <= 100:
                                    # bash marks directories with a trailing /
                                    for ci in range(len(candidates)):
                                        try:
                                            if be.api.fs.isdir(
                                                candidates[ci]
                                            ) == 1 and not candidates[ci].endswith("/"):
                                                candidates[ci] += "/"
                                        except (OSError, IndexError):
                                            pass
                                    del ci
                                if len(candidates) > 100:
                                    orig = term.buf[1]
                                    term.write()
                                    term.write(
                                        "Display all "
                                        + str(len(candidates))
                                        + " possibilities? (y or n)"
                                    )
                                    term.program()
                                    ans = ""
                                    if term.buf[0] == 0:
                                        if term.buf[1] == orig + "y":
                                            ans = "y"
                                        elif term.buf[1] == orig + "n":
                                            ans = "n"
                                        elif term.buf[1] == orig:
                                            # bare enter: run the line
                                            command_input = orig
                                    if ans:
                                        term.buf[1] = orig
                                    if ans == "y":
                                        term.write()
                                        compl_show(
                                            [
                                                i[len(dirpart) :]
                                                for i in candidates
                                                if not i[len(dirpart) :].startswith("_")
                                            ]
                                        )
                                        term.write()
                                    term.buf[0] = ""
                                    term.focus = 0
                                elif len(candidates) > 1:
                                    term.write()
                                    compl_show(
                                        [
                                            i[len(dirpart) :]
                                            for i in candidates
                                            if not i[len(dirpart) :].startswith("_")
                                        ]
                                    )
                                    term.focus = 0
                                    term.write()
                                elif len(candidates) == 1:
                                    term.clear_line()
                                    try:
                                        if be.api.fs.isdir(
                                            candidates[0]
                                        ) == 1 and not candidates[0].endswith("/"):
                                            candidates[0] += "/"
                                    except (OSError, IndexError):
                                        pass
                                    if lent > 1:
                                        term.buf[1] = " ".join(
                                            slicedd[:-1]
                                            + [candidates[0].replace(" ", "\\ ")]
                                        )
                                    else:
                                        term.buf[1] = candidates[0]
                                    term.focus = 0
                                else:
                                    term.clear_line()
                                be.io.ledset(1)  # idle
                            else:
                                term.clear_line()
                        elif term.buf[0] is 4:  # up
                            be.io.ledset(2)  # keyact
                            try:
                                neww = be.history.gett(be.history.nav[0] + 1)
                                # if no historyitem, we wont run the items below
                                if not be.history.nav[0]:
                                    be.history.nav[2] = term.buf[1]
                                    be.history.nav[1] = term.focus
                                term.buf[1] = neww
                                be.history.nav[0] += 1
                                term.focus = 0
                            except IndexError:
                                pass
                            term.clear_line()
                            be.io.ledset(1)  # idle
                        elif term.buf[0] is 7:  # down
                            be.io.ledset(2)  # keyact
                            if be.history.nav[0] > 0:
                                if be.history.nav[0] > 1:
                                    term.buf[1] = be.history.gett(be.history.nav[0] - 1)
                                    be.history.nav[0] -= 1
                                    term.focus = 0
                                else:
                                    # have to give back the temporarily stored one
                                    term.buf[1] = be.history.nav[2]
                                    term.focus = be.history.nav[1]
                                    be.history.nav[0] = 0
                            term.clear_line()
                            be.io.ledset(1)  # idle
                        elif term.buf[0] in [11, 12]:  # pgup / pgdw
                            term.clear_line()
                        elif term.buf[0] is 13:  # Ctrl + L (clear screen)
                            term.clear()
                        elif term.buf[0] is 14:  # overflow
                            store = term.buf[1]
                            term.focus = 0
                            term.buf[1] = ""
                            term.trigger_dict["prefix"] = "> "
                            term.clear_line()
                            term.program()
                            if term.buf[0] is 0:  # enter
                                be.history.nav[0] = 0
                                command_input = store + term.buf[1]
                                term.buf[1] = ""
                                term.write()
                            elif term.buf[0] is 14:  # more lines
                                store += term.buf[1]
                                be.history.nav[0] = 0
                                term.buf[1] = ""
                                term.focus = 0
                                term.clear_line()
                            else:  # not gonna
                                term.buf[0] = ""
                                term.focus = 0
                                be.history.nav[0] = 0
                        elif term.buf[0] is 20:  # console disconnected
                            if not be.api.console_connected():
                                be.based.run("runparts /etc/hooks/disconnect.d/")
                            be.based.command.exec(
                                pv[0]["root"] + "/bin/_waitforconnection.lja"
                            )

                if not pv[0]["Exit"]:
                    res = ""
                    if led:
                        be.io.ledset(3)  # act
                    if not (
                        command_input == ""
                        or command_input.isspace()
                        or command_input.startswith("#")
                    ):
                        # Save to history
                        if command_input.startswith(" "):
                            while command_input.startswith(" "):
                                command_input = command_input[1:]
                        else:
                            be.history.appen(command_input.strip())

                        # Backup history
                        vr("based_hist", be.history.historyy.copy())
                        vr("based_hist_sz", be.history.sz)

                        # Fetch list of commands
                        seglist = be.based.parse_pipes(command_input)
                        prev = "0"
                        for idx in range(len(seglist)):
                            if pv[0]["Exit"]:
                                break
                            segd = seglist[idx]
                            jn = segd["join"]
                            if jn == "&&" and prev != "0":
                                continue
                            if jn == "||" and prev == "0":
                                continue
                            be.api.setvar("out", None)
                            be.api.setvar("return", None)
                            # Input redirection: file into the in var
                            for r in segd["redirs"]:
                                if r[0] == "<":
                                    wds = be.based._lex_scan(r[1])
                                    if len(wds):
                                        with be.api.fs.open(wds[0][0], "r") as f:
                                            # Read only the cap (+1 sentinel
                                            # byte) so RAM stays bounded.
                                            fdata = f.read(2049) if f else ""
                                        if len(fdata) > 2048:
                                            fdata = fdata[:2048]
                                            dmtex(
                                                "based: stdin capture"
                                                " truncated at 2048 bytes"
                                            )
                                        be.api.setvar("in", fdata)
                                        del fdata
                            nxt = seglist[idx + 1] if idx + 1 < len(seglist) else None
                            # Redirected tail segments have no nxt to
                            # carry the capture through; gate only the
                            # pipe join on its existence.
                            docap = (
                                (nxt is not None and nxt["join"] == "|")
                                or ">" in [r[0] for r in segd["redirs"]]
                                or ">>" in [r[0] for r in segd["redirs"]]
                            )
                            cdata = None
                            interrupted = False
                            try:
                                # Mark the run as driver-owned so its
                                # tail does not double-print/clear.
                                be.based._in_driver = True
                                if docap:
                                    cdata = be.based._capture_run(segd["cmd"])
                                else:
                                    be.based.run(segd["cmd"])
                            except KeyboardInterrupt:
                                """
                                DO NOT REMOVE.

                                Without this, it will be caught in a
                                higher-up-the-stack `except KeyboardInterrupt`.
                                """
                                pv[0]["Break"] = False
                                be.api.setvar("return", "1")
                                backtrack_to_process(stored_pid)
                                interrupted = True
                            except Exception as Err:
                                term.flush_writes()
                                be.based.error(20, format_exception(Err))
                                backtrack_to_process(stored_pid)
                            finally:
                                be.based._in_driver = False
                            if interrupted:
                                term.write("^C")
                                break
                            outv = be.api.getvar("out")
                            if docap:
                                # $out set by the command takes
                                # precedence over captured stdout.
                                data = outv if outv is not None else cdata
                                if data is not None:
                                    for r in segd["redirs"]:
                                        if r[0] == ">":
                                            be.based._redir_write(r[1], data, "w")
                                        elif r[0] == ">>":
                                            be.based._redir_write(r[1], data, "a")
                                if nxt is not None:
                                    if outv is not None:
                                        be.api.setvar("in", outv)
                                    elif nxt["join"] == "|" and cdata is not None:
                                        be.api.setvar("in", cdata)
                            elif outv is not None:
                                # Print on consume: unconsumed $out is
                                # written by the driver verbatim.
                                if nxt is None:
                                    term.nwrite(
                                        outv if isinstance(outv, str) else str(outv)
                                    )
                                else:
                                    be.api.setvar("in", outv)
                            del cdata
                            be.api.setvar("out", None)
                            rv = be.api.getvar("return")
                            prev = (
                                "0"
                                if (rv is None) or (str(rv) in ("0", ""))
                                else str(rv)
                            )
                        # The data channels do not outlive the line;
                        # $return stays as the line's final exit code.
                        be.api.setvar("in", None)
                        be.api.setvar("out", None)
                        del seglist

                        gc.collect()
                        gc.collect()
                    if led:
                        be.io.ledset(1)  # idle
                    gc.collect()
                    gc.collect()
                    end_process()
                    return res
