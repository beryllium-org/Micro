rename_process("grep")
import re as _grep_re

try:
    vr("grep.re", _grep_re)
finally:
    del _grep_re

vr("opts", be.api.xarg())

if "e" in vr("opts")["o"]:
    vr("pat_val", vr("opts")["o"]["e"])
    if isinstance(vr("pat_val"), (list, tuple)):
        vr("patterns", [])
        for pv[get_pid()]["candidate"] in vr("pat_val"):
            if vr("candidate") is not None:
                vra("patterns", str(vr("candidate")))
        vr("pattern", "|".join(vr("patterns")))
    else:
        vr("pattern", str(vr("pat_val")))
    vr("files", vr("opts")["w"])
else:
    if len(vr("opts")["w"]) > 0:
        vr("pattern", vr("opts")["w"][0])
        vr(
            "files",
            (
                vr("opts")["w"][1:]
                if len(vr("opts")["w"]) > 1
                else ([vr("opts")["w"][0]] if len(vr("opts")["w"]) == 1 else [])
            ),
        )
    else:
        vr("pattern", "")
        vr("files", [])

if vr("pattern") != "":
    vr("opts")["tmp_p"] = str(vr("pattern")).strip()
    vr("pattern", vr("opts")["tmp_p"])

vr("is_inv", "v" in vr("opts")["o"])
vr("is_ln", "n" in vr("opts")["o"])
vr("is_cnt", "c" in vr("opts")["o"])

vr("in_in", be.api.getvar("in"))
if vr("in_in") is not None and len(vr("opts")["w"]) <= 1:
    # No file args: grep the $in when set
    vr("ptxt", vr("in_in"))
    if vr("ptxt") is not None:
        vr("files", [])
        vr("plines", vr("ptxt").split("\n"))
        if vr("plines")[-1] == "":
            vr("plines", vr("plines")[:-1])
        vr("count", 0)
        for pv[get_pid()]["i"], pv[get_pid()]["line"] in enumerate(vr("plines")):
            vr("match_obj", vr("grep.re").search(vr("pattern"), vr("line")))

            if (vr("match_obj") and not vr("is_inv")) or (
                not vr("match_obj") and vr("is_inv")
            ):
                if vr("is_cnt"):
                    vr("count", vr("count") + 1)
                else:
                    vr("prefix", "")
                    if vr("is_ln"):
                        vr("prefix", str(pv[get_pid()]["i"] + 1) + ":")
                    term.nwrite(vr("prefix") + vr("line") + "\n")
        if vr("is_cnt"):
            term.write(str(vr("count")))

for pv[get_pid()]["fpath"] in vr("files"):
    try:
        vr("display_name", vr("fpath"))
        if "/" in vr("fpath"):
            vr("parts", vr("fpath").split("/"))
            vr("display_name", "/" + vr("parts")[-1])

        vr("count", 0)

        with be.api.fs.open(vr("fpath")) as pv[get_pid()]["fobj"]:
            if vr("fobj") is None:
                raise OSError("cannot open file")
            vr("i", 0)
            while True:
                vr("line", vr("fobj").readline())
                if not vr("line"):
                    break
                vrp("i")
                vr("match_obj", vr("grep.re").search(vr("pattern"), vr("line")))

                if (vr("match_obj") and not vr("is_inv")) or (
                    not vr("match_obj") and vr("is_inv")
                ):
                    if vr("is_cnt"):
                        vr("count", vr("count") + 1)
                    else:
                        vr("ln", str(vr("i")))
                        vr("prefix", "")
                        if vr("is_ln"):
                            vr("prefix", vr("ln") + ":")
                        term.nwrite(
                            "{}:{}{}".format(
                                vr("display_name"), vr("prefix"), vr("line")
                            )
                        )

        if vr("is_cnt") and vr("count") > 0:
            term.write("{}:{}\n".format(vr("display_name"), str(vr("count"))))

    except OSError as _grep_error:
        try:
            term.write("grep: " + vr("fpath") + ": " + str(_grep_error) + "\n")
        finally:
            del _grep_error
    finally:
        pv[get_pid()].pop("fobj", None)
