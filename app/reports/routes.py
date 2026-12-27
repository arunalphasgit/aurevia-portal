import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd
from flask import Blueprint, render_template, send_file, abort
from ..models import Student
from ..utils import admin_required, STATUSES

bp = Blueprint("reports", __name__, url_prefix="/reports")
PALETTE = ["#2563EB", "#7C3AED", "#14213D", "#16A34A", "#F59E0B", "#0EA5E9", "#EC4899"]


def frame():
    rows = [dict(register_number=s.register_number, name=s.full_name, department=s.department, course=s.course, year=s.year_of_study,
                 gender=s.gender, status=s.application.status, registered=s.created_at) for s in Student.query.all()]
    df = pd.DataFrame(rows, columns=["register_number", "name", "department", "course", "year", "gender", "status", "registered"])
    df["month"] = pd.to_datetime(df["registered"]).dt.strftime("%Y-%m")
    return df


def summary(df):
    total = len(df)
    approved = int((df.status == "Approved").sum())
    monthly = df.groupby("month").size()
    growth = float(np.round(np.mean(np.diff(monthly.values)), 2)) if len(monthly) > 1 else 0.0
    return dict(total=total, approval_rate=round(approved / total * 100, 1) if total else 0, avg_year=round(float(np.mean(df.year)), 2) if total else 0,
                avg_monthly=round(float(np.mean(monthly.values)), 1) if len(monthly) else 0, growth=growth,
                peak=monthly.idxmax() if len(monthly) else "-")


def draw(kind, df, ax):
    if df.empty:
        ax.text(0.5, 0.5, "No data", ha="center"); return
    if kind == "dept":
        d = df.groupby("department").size().sort_values()
        ax.barh(d.index, d.values, color="#2563EB"); ax.set_title("Students by department")
    elif kind == "status":
        d = df.groupby("status").size().reindex(STATUSES).fillna(0)
        ax.pie(d.values, labels=d.index, autopct="%1.0f%%", colors=["#F59E0B", "#7C3AED", "#16A34A", "#DC2626"], startangle=90); ax.set_title("Application status")
    elif kind == "monthly":
        d = df.groupby("month").size()
        ax.plot(d.index, d.values, marker="o", color="#7C3AED", lw=2.5); ax.fill_between(d.index, d.values, alpha=.15, color="#7C3AED")
        ax.set_title("Monthly admissions"); ax.tick_params(axis="x", rotation=45)
    elif kind == "course":
        d = df.groupby("course").size().sort_values(ascending=False)
        ax.bar(d.index, d.values, color=PALETTE[:len(d)] * 2); ax.set_title("Students by course")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)


@bp.route("/")
@admin_required
def index():
    df = frame()
    dept = df.groupby("department").agg(total=("name", "count"), approved=("status", lambda s: int((s == "Approved").sum()))).reset_index()
    course = df.groupby("course").size().reset_index(name="total").sort_values("total", ascending=False)
    monthly = df.groupby("month").size()
    return render_template("reports.html", sm=summary(df), dept=dept.to_dict("records"), course=course.to_dict("records"),
                           monthly=dict(labels=list(monthly.index), values=[int(x) for x in monthly.values]),
                           course_chart=dict(labels=list(course.course), values=[int(x) for x in course.total]),
                           gender=df.groupby("gender").size().to_dict())


@bp.route("/chart/<kind>.png")
@admin_required
def chart(kind):
    if kind not in ("dept", "status", "monthly", "course"):
        abort(404)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    draw(kind, frame(), ax)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=110); plt.close(fig); buf.seek(0)
    return send_file(buf, mimetype="image/png")


@bp.route("/download/excel")
@admin_required
def excel():
    df = frame(); sm = summary(df)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        pd.DataFrame(list(sm.items()), columns=["Metric", "Value"]).to_excel(w, sheet_name="Summary", index=False)
        df.drop(columns=["registered"]).to_excel(w, sheet_name="Students", index=False)
        df.groupby("department").size().reset_index(name="students").to_excel(w, sheet_name="By Department", index=False)
        df.groupby("course").size().reset_index(name="students").to_excel(w, sheet_name="By Course", index=False)
        df.groupby("month").size().reset_index(name="admissions").to_excel(w, sheet_name="Monthly", index=False)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="aurevia_report.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@bp.route("/download/pdf")
@admin_required
def pdf():
    df = frame(); sm = summary(df)
    buf = io.BytesIO()
    with PdfPages(buf) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69)); fig.text(.1, .93, "AUREVIA - Student Report", fontsize=22, color="#14213D", weight="bold")
        y = .86
        for k, v in sm.items():
            fig.text(.1, y, k.replace("_", " ").title(), fontsize=12); fig.text(.55, y, str(v), fontsize=12, weight="bold"); y -= .04
        pdf.savefig(fig); plt.close(fig)
        fig, axes = plt.subplots(2, 2, figsize=(8.27, 11.69))
        for kind, ax in zip(("dept", "status", "monthly", "course"), axes.flat):
            draw(kind, df, ax)
        fig.tight_layout(pad=3); pdf.savefig(fig); plt.close(fig)
    buf.seek(0)
    return send_file(buf, as_attachment=True, download_name="aurevia_report.pdf", mimetype="application/pdf")
