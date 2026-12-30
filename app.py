import os
from pathlib import Path

from shiny import App, ui, reactive, render

import polars as pl

from data import get_data
from i18n import i18n, set_language
import plotly.express as px


def apply_plot_interaction_defaults(fig):
   fig.update_layout(dragmode="pan")
   fig.update_layout(modebar_remove=['select2d', 'lasso2d'])
   return fig


def _plotly_html(fig, height):
   return ui.HTML(
      fig.to_html(
         full_html=False,
         include_plotlyjs=False,
         default_width="100%",
         default_height=height,
         config={"displaylogo": False, "responsive": True},
      )
   )


# compile ui
app_ui = ui.page_fluid(
   ui.include_js(Path(__file__).parent / "www" / "plotly.min.js"),
   ui.row(
      ui.tags.div(
         {"class": "col-12 col-xl-6"},
         ui.output_ui("time_plot"),
      ),
      ui.tags.div(
         {"class": "col-12 col-xl-6"},
         ui.output_ui("category_plot"),
      ),
   ),
   ui.tags.footer(
      ui.tags.a(
         "京ICP备2026080251号-1",
         href="https://beian.miit.gov.cn/",
         target="_blank",
         style="text-decoration: none; color: #888;",
      ),
      style="text-align: center; padding: 12px 0; font-size: 0.85em;",
   ),
)


def server(input, output, session):

   @reactive.calc
   def lang():
       query = session.clientdata.url_search()
       params = {}
       if query.startswith("?"):
           query = query[1:]
       for pair in query.split("&"):
           if "=" in pair:
               k, v = pair.split("=", 1)
               params[k] = v
       # Query param takes precedence; fall back to env var; ultimate default CN
       return params.get("lang") or os.getenv("LANGUAGE", "CN")

   @reactive.calc
   def df():
       """Load the language-appropriate dataset (cached per language)."""
       return get_data(lang())

   @render.ui
   def time_plot():
      set_language(lang())
      data = df()
      freq = (
         data.group_by("Announcement_Year")
         .agg(pl.len().alias("frequency"))
         .sort("Announcement_Year")
      )
      fig = px.bar(
         freq,
         x="Announcement_Year",
         y="frequency",
         title=i18n("气候目标年度发布数量"),
         labels={"Announcement_Year": i18n("发布年份"), "frequency": i18n("数量")},
         color_discrete_sequence=["#385E4B"]
      )
      fig.update_xaxes(title_text=i18n("发布年份"), tickangle=-45)
      fig.update_yaxes(title_text=i18n("数量"))
      fig.update_layout(yaxis_fixedrange=True)
      fig.update_layout(
         xaxis_tickangle=-45,
         plot_bgcolor="white",
         paper_bgcolor="white"
      )
      return _plotly_html(apply_plot_interaction_defaults(fig), "460px")

   @render.ui
   def category_plot():
      set_language(lang())
      data = df()
      category_freq = (
         data.group_by("Target_Category")
         .agg(pl.len().alias("frequency"))
         .sort("frequency")
      )
      fig = px.bar(
         category_freq,
         x="frequency",
         y="Target_Category",
         title=i18n("气候目标类型发布数量"),
         labels={"frequency": i18n("数量"), "Target_Category": i18n("气候目标类型")},
         color_discrete_sequence=["#385E4B"]
      )
      fig.update_yaxes(title_text=i18n("气候目标类型"))
      fig.update_xaxes(title_text=i18n("数量"))
      fig.update_layout(
         plot_bgcolor="white",
         paper_bgcolor="white"
      )
      return _plotly_html(apply_plot_interaction_defaults(fig), "530px")

app = App(app_ui, server, debug=False)
