"""Local accessibility practice UI; no study collection or production authority.

Run with the locked optional reference-v2-runtime environment.
The original hash-bound app.py remains an unchanged historical reference.
"""

from __future__ import annotations

import argparse
import html
import io
from pathlib import Path

from pelicanbench.human_reference import PracticeCalibration
from pelicanbench.optional_runtime import verify_json_runtime

# Reject vulnerable or substituted JSON runtimes before importing Gradio.
JSON_RUNTIME = verify_json_runtime()

import cairosvg  # ruff: ignore[module-import-not-at-top-of-file]
import gradio as gr  # ruff: ignore[module-import-not-at-top-of-file]
from PIL import Image  # ruff: ignore[module-import-not-at-top-of-file]

ROOT = Path(__file__).resolve().parents[2]
STYLE = Path(__file__).with_name("reference_v2.css").read_text(encoding="utf-8")
NEUTRAL_ALT = "Practice artwork. Use image enlargement, or choose text-supported practice."


def practice_image(name: str) -> Image.Image:
    """Rasterize only the two fixed first-party public fixtures."""
    source = ROOT / "benchmark/fixtures/svg" / f"pelican-bicycle-{name}.svg"
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=source.read_bytes()))).convert("RGB")


def status_markup(message: str, *, error: bool = False) -> str:
    role = "alert" if error else "status"
    return f'<p role="{role}" aria-live="polite" aria-atomic="true">{html.escape(message)}</p>'


def updates(session: PracticeCalibration, message: str, *, error: bool = False) -> tuple:
    view = session.view()
    return (
        session,
        status_markup(message, error=error),
        gr.update(value=view.prompt or "", visible=view.prompt is not None),
        gr.update(value=view.description or "", visible=view.description is not None),
        gr.update(visible=view.next_stage == "blind-recognition"),
        gr.update(visible=view.next_stage == "prompt-aware-criteria"),
        gr.update(visible=view.next_stage == "pairwise-preference"),
        gr.update(interactive=not view.completed_stages),
    )


def submit(session: PracticeCalibration, stage: str, fields: dict) -> tuple:
    try:
        view = session.submit(stage, fields)
    except ValueError:
        # Do not echo submitted text into HTML or log it to the terminal.
        return updates(
            session,
            "Response not accepted. Complete each text field and enter numbers in the stated ranges. "
            "Earlier stages stay locked; use Stop and clear to start again.",
            error=True,
        )
    message = (
        f"Practice stage {len(view.completed_stages)} of 3 locked. Continue with the next section."
        if view.next_stage
        else "Practice complete. No study response was saved. Stop and clear to discard this session."
    )
    return updates(session, message)


def blind(session, animal, mobile_object, relation, confidence):
    return submit(
        session,
        "blind-recognition",
        {
            "animal_open_text": animal,
            "mobile_object_open_text": mobile_object,
            "relation_open_text": relation,
            "recognition_confidence": confidence,
        },
    )


def criteria(
    session,
    animal_defects,
    object_defects,
    interaction_defects,
    animal_rating,
    object_rating,
    interaction_rating,
    confidence,
):
    return submit(
        session,
        "prompt-aware-criteria",
        {
            "animal_defects": animal_defects,
            "object_defects": object_defects,
            "interaction_defects": interaction_defects,
            "animal_rating_1_to_5": animal_rating,
            "object_rating_1_to_5": object_rating,
            "interaction_rating_1_to_5": interaction_rating,
            "criterion_confidence": confidence,
        },
    )


def pairwise(session, winner):
    return submit(session, "pairwise-preference", {"pairwise_winner": winner})


def change_support(enabled):
    session = PracticeCalibration(text_support=enabled)
    message = (
        "Text-supported practice: the description is available now. This mode is not blind recognition."
        if enabled
        else "Visual practice: describe the artwork before seeing the prompt."
    )
    return updates(session, message)


def build_demo() -> gr.Blocks:
    with gr.Blocks(
        title="PelicanBench accessibility practice",
        analytics_enabled=False,
        delete_cache=(60, 300),
    ) as demo:
        session = gr.State(lambda: PracticeCalibration(), time_to_live=900)
        gr.Markdown(
            "# Accessibility practice\n\n"
            "Try the controls using public practice artwork. This is not a study or a recruitment invitation. "
            "Use made-up practice answers only; do not enter personal information. "
            "Answers remain temporarily in this local server's memory and are not written to a research store.\n\n"
            "Use Tab and Shift+Tab to move, Enter or Space to activate buttons, and the number fields to type ratings. "
            "Browser zoom and image enlargement are available. Stop at any time."
        )
        support = gr.Checkbox(
            label="Use text-supported practice (not blind recognition)", value=False
        )
        status = gr.HTML(
            status_markup("Stage 1 of 3: describe the artwork."), elem_id="practice-status"
        )
        description = gr.Textbox(
            label="Practice image description", visible=False, interactive=False
        )
        gr.Image(
            value=practice_image("valid"),
            label="Practice artwork",
            alt_text=NEUTRAL_ALT,
            interactive=False,
            format="png",
            buttons=["fullscreen"],
        )
        prompt = gr.Textbox(label="Generation prompt", visible=False, interactive=False)
        with gr.Group() as first:
            gr.Markdown("## Stage 1: Describe the artwork", elem_id="practice-first")
            animal = gr.Textbox(label="What animal is depicted?", max_length=2000)
            mobile_object = gr.Textbox(label="What mobile object is depicted?", max_length=2000)
            relation = gr.Textbox(
                label="What is the animal doing in relation to it?", max_length=2000
            )
            confidence = gr.Number(
                value=lambda: None,
                label="Recognition confidence (0 to 100)",
                placeholder="Enter a number",
                minimum=0,
                maximum=100,
                step=1,
            )
            lock = gr.Button("Lock practice description and reveal prompt")
        with gr.Group(visible=False) as second:
            gr.Markdown("## Stage 2: Describe defects and rate", elem_id="practice-second")
            gr.Markdown("Describe a visible defect, or type 'none observed' or 'unable to judge'.")
            animal_defects = gr.Textbox(label="Animal defects", max_length=2000)
            object_defects = gr.Textbox(label="Mobile-object defects", max_length=2000)
            interaction_defects = gr.Textbox(label="Interaction/contact defects", max_length=2000)
            animal_rating = gr.Number(
                value=lambda: None,
                label="Animal rating (1 to 5)",
                placeholder="Enter a number",
                minimum=1,
                maximum=5,
                step=1,
            )
            object_rating = gr.Number(
                value=lambda: None,
                label="Object rating (1 to 5)",
                placeholder="Enter a number",
                minimum=1,
                maximum=5,
                step=1,
            )
            interaction_rating = gr.Number(
                value=lambda: None,
                label="Interaction rating (1 to 5)",
                placeholder="Enter a number",
                minimum=1,
                maximum=5,
                step=1,
            )
            criterion_confidence = gr.Number(
                value=lambda: None,
                label="Criterion confidence (0 to 100)",
                placeholder="Enter a number",
                minimum=0,
                maximum=100,
                step=1,
            )
            criterion_submit = gr.Button("Lock practice criterion response")
        with gr.Group(visible=False) as third:
            gr.Markdown("## Stage 3: Compare two practice drawings", elem_id="practice-third")
            gr.Markdown(
                "These are two different, fixed public fixtures. Their order is not a randomized study assignment. "
                "The comparison illustrates the controls; it produces no benchmark result."
            )
            with gr.Row():
                gr.Image(
                    value=practice_image("valid"),
                    label="Drawing A",
                    alt_text="Practice drawing A, the artwork from stages 1 and 2.",
                    interactive=False,
                    format="png",
                    buttons=["fullscreen"],
                )
                gr.Image(
                    value=practice_image("broken"),
                    label="Drawing B",
                    alt_text="Practice drawing B, a bird-like shape above two disconnected circles. This is an authored practice description.",
                    interactive=False,
                    format="png",
                    buttons=["fullscreen"],
                )
            gr.Markdown(
                "Choose your overall preference. Activating a choice locks it and finishes practice."
            )
            choose_a = gr.Button("Choose A and finish practice")
            choose_b = gr.Button("Choose B and finish practice")
            choose_tie = gr.Button("Choose tie and finish practice")
        stop = gr.Button("Stop and clear practice")
        gr.Markdown(
            "## Accessibility and study limits\n\n"
            "Text-supported practice includes an authored image description and cannot measure blind recognition. "
            "Actual accessibility co-design, assistive-technology testing, consent, qualified storage and human review "
            "are still required before participant use. This local practice interface is not approved for collecting ratings."
        )
        shared = [session, status, prompt, description, first, second, third, support]
        fields = [
            animal,
            mobile_object,
            relation,
            confidence,
            animal_defects,
            object_defects,
            interaction_defects,
            animal_rating,
            object_rating,
            interaction_rating,
            criterion_confidence,
        ]
        options = {
            "api_visibility": "private",
            "concurrency_id": "practice",
            "concurrency_limit": 1,
            "show_progress": "hidden",
        }
        support.change(change_support, support, shared, **options)
        lock.click(blind, [session, animal, mobile_object, relation, confidence], shared, **options)
        criterion_submit.click(
            criteria,
            [
                session,
                animal_defects,
                object_defects,
                interaction_defects,
                animal_rating,
                object_rating,
                interaction_rating,
                criterion_confidence,
            ],
            shared,
            **options,
        )
        choose_a.click(lambda value: pairwise(value, "A"), session, shared, **options)
        choose_b.click(lambda value: pairwise(value, "B"), session, shared, **options)
        choose_tie.click(lambda value: pairwise(value, "tie"), session, shared, **options)

        def reset():
            # Drop the sole server-side reference and clear every browser input.
            base = list(updates(PracticeCalibration(), "Practice cleared. Stage 1 is ready."))
            base[-1] = gr.update(value=False, interactive=True)
            return (*base, *[gr.update(value=None) for _ in fields])

        stop.click(reset, [], [*shared, *fields], **options)
    return demo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7860)
    args = parser.parse_args()
    build_demo().launch(
        server_name="127.0.0.1",
        server_port=args.port,
        share=False,
        inbrowser=False,
        enable_monitoring=False,
        run_history=False,
        footer_links=[],
        state_session_capacity=8,
        strict_cors=True,
        max_file_size="1kb",
        blocked_paths=[str(ROOT)],
        css=STYLE,
        theme=gr.themes.Default(font=["Arial", "sans-serif"], font_mono=["monospace"]),
        app_kwargs={"docs_url": None, "redoc_url": None},
    )


if __name__ == "__main__":
    main()
