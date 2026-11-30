"""Report formats. Markdown is produced by planner.report.render; add a PDF renderer here later."""

FORMATS = ("markdown",)


def report_file_name(dive_date) -> str:
    return f"flyingfish-plan-{dive_date.isoformat()}.md"
