"""A report survives tab closure, but is local to this server process."""

from __future__ import annotations

import json
import secrets
import time

from ionbus_flapi import (
    DownloadResponse,
    FlapiPage,
    HtmlComponent,
    JobError,
    JobStore,
    JobUnavailable,
    get_request_context,
    prepare_route,
    register_api_endpoint,
    register_endpoint,
    register_shutdown_callback,
    require_json_post,
    set_cookie,
)

COOKIE = "flapi_demo_reports"


def report(progress, fail=False):
    rows = ["Batch,Shares"]
    for batch in range(1, 11):
        time.sleep(1)
        if fail and batch == 4:
            raise JobError("Report failed. Simulated input is missing.")
        rows.append(f"{batch},{batch * 100}")
        progress(batch * 10, f"Processed batch {batch} of 10")
    return ("\r\n".join(rows) + "\r\n").encode()


def url(name):
    return prepare_route("LiveData", name)


def owner():
    request = get_request_context()
    if user := getattr(request, "authenticated_user", None):
        return "user:" + user
    cookie = request.cookies.get(COOKIE)
    return "session:" + cookie if cookie else ""


def reports():
    if not owner():
        set_cookie(
            COOKIE,
            secrets.token_urlsafe(32),
            max_age=None,
            httponly=True,
            samesite="Lax",
            secure=get_request_context().base_url.startswith("https://"),
        )
    return FlapiPage(
        title="Track a background job by ID",
        intro_markdown="""
            Click **Run report**. Python assigns a timestamped job ID and works
            in the background. Open the details tab to follow the same job from
            two pages.
        """,
        objects=[HtmlComponent(f"""
        <p>The report takes ten seconds. Results expire ten minutes after completion.</p>
        <label><input id="fail" type="checkbox">Simulate a failure</label>
        <button id="run">Run report</button>
        <p role="status" id="notice"></p>
        <script>
        document.querySelector('#run').onclick = async function () {{
            this.disabled = true;
            const notice = document.querySelector('#notice');
            try {{
                const response = await fetch({json.dumps(url("submit_report"))}, {{
                    method: "POST", headers: {{"Content-Type":"application/json"}},
                    body: JSON.stringify({{fail: document.querySelector('#fail').checked}})
                }});
                const data = await response.json();
                if (data.id) {{
                    location.assign({json.dumps(url("progress"))} + "?id=" + data.id);
                    return;
                }}
                notice.textContent = data.message || "Submission failed.";
            }} catch {{
                notice.textContent = "Could not confirm submission.";
            }}
            this.disabled = false;
        }};
        </script>""")],
    )


def unavailable():
    return "Report expired or unavailable in this browser."


def tracking(job, details=False):
    if not job:
        return unavailable()
    other = "progress" if details else "details"
    extra = (
        f"<p>Job {job.id} · 10 batches of simulated trades</p>"
        if details
        else ""
    )
    return FlapiPage(
        title="Report " + ("details" if details else "progress"),
        intro_markdown="""
            Each tab polls the same job ID. Opening another tab never submits a
            second job.
        """,
        objects=[HtmlComponent(f"""
        {extra}
        <progress max="100" id="percent"></progress>
        <p id="notice" role="status"></p>
        <a href="{url(other)}?id={job.id}" target="_blank">Open {other}</a>
        <a hidden id="result" href="{url("result")}?id={job.id}">View result</a>
        <script>
        async function pollReport() {{
            const notice = document.querySelector("#notice");
            try {{
                const response = await fetch("{url("report_status")}?id={job.id}",
                    {{cache:"no-store", signal: AbortSignal.timeout(15000)}});
                const status = await response.json();
                if (!status.state) throw Error();
                notice.textContent = status.message;
                document.querySelector("#percent").value = status.percent;
                if (status.state === "complete")
                    document.querySelector("#result").hidden = false;
                if (!["running","queued"].includes(status.state)) return;
            }} catch {{
                notice.textContent = "Reconnecting…";
            }}
            setTimeout(pollReport, 750);
        }}
        pollReport();
        </script>""")],
    )


def register():
    store = JobStore(per_owner=10)
    register_shutdown_callback(store.shutdown)

    def lookup():
        return store.get(owner(), get_request_context().args.get("id", ""))

    @require_json_post
    def submit():
        request = get_request_context()
        if not owner() or not isinstance(request.json, dict):
            return {"message": "Enable cookies and reload the report page."}
        fail = request.json.get("fail") is True
        try:
            return {
                "id": store.submit(
                    owner(), lambda update: report(update, fail)
                )
            }
        except JobUnavailable as error:
            return {"message": str(error)}

    def status():
        job = lookup()
        if not job:
            return {
                "state": "unavailable",
                "percent": 0,
                "message": unavailable(),
            }
        return {
            "state": job.state,
            "percent": job.percent,
            "message": job.message,
        }

    def result():
        job = lookup()
        if not job or job.state != "complete":
            return unavailable()
        return FlapiPage(
            title="Completed report",
            intro_markdown="""
                The original job ID retrieves the completed result. Download the
                CSV without rerunning the calculation.
            """,
            objects=[
                HtmlComponent(
                    f"<p>Processed 10 batches. Job {job.id}</p>"
                    f'<a href="{url("report_csv")}?id={job.id}">Download CSV</a>'
                )
            ],
        )

    def download():
        job = lookup()
        if not job or job.state != "complete":
            return unavailable()
        return DownloadResponse(job.result, "report.csv", "text/csv")

    register_endpoint(
        "LiveData",
        "reports",
        reports,
        ep_description="Submit a report and track it across tabs.",
    )
    register_api_endpoint(
        "LiveData",
        "submit_report",
        submit,
        methods=["POST"],
        register_api_docs=False,
    )
    register_api_endpoint(
        "LiveData", "report_status", status, register_api_docs=False
    )
    for name, handler in [
        ("progress", lambda: tracking(lookup())),
        ("details", lambda: tracking(lookup(), True)),
        ("result", result),
        ("report_csv", download),
    ]:
        register_endpoint(
            "LiveData",
            name,
            handler,
            ep_description="Use one job ID to check progress and retrieve results.",
            show_in_dir=False,
            show_in_dropdown=False,
        )
