"""
European Feed — TikTok Carousel Idea Generator

Conversational CLI: ideate on topics, approve, then generate carousel posts.
Results are shown in terminal and pushed to Google Sheets.
"""

import re
import sys
import threading
import time
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.live import Live
from rich.text import Text
from rich.rule import Rule
from rich.columns import Columns

from ai import chat_ideate, generate_carousel
from sheets import append_carousel
from memory import (
    is_available as memory_available,
    get_memory_context,
    start_conversation,
    save_message,
    add_memory_fact,
)

console = Console()


def _run_with_typing_indicator(label: str, fn, *args, **kwargs):
    """Run a slow function while showing animated '...' typing indicator."""
    result = [None]
    error = [None]

    def run():
        try:
            result[0] = fn(*args, **kwargs)
        except Exception as e:
            error[0] = e

    thread = threading.Thread(target=run)
    thread.start()

    with Live(console=console, refresh_per_second=4) as live:
        frame = 0
        while thread.is_alive():
            dots = "." * ((frame % 3) + 1)
            live.update(Text(f"Loading {dots}", style="dim"))
            frame += 1
            time.sleep(0.25)
        thread.join()

    if error[0]:
        raise error[0]
    return result[0]


def _parse_numbered_options(text: str) -> tuple[str, list[str]]:
    """
    Parse numbered options from AI response (e.g. "1. X 2. Y 3. Z").
    Returns (intro_text, options_list). options_list empty if no options found.
    """
    options = []
    pattern = re.compile(r"^\s*\d+[\.\)]\s*(.+)$", re.MULTILINE)
    for m in pattern.finditer(text):
        options.append(m.group(1).strip())
    if len(options) < 2:
        return text, []
    # Extract intro (text before first option)
    first_match = pattern.search(text)
    intro = text[: first_match.start()].strip() if first_match else ""
    return intro, options


def _display_options_boxes(options: list[str]) -> None:
    """Display options in separate boxes, 2 per row, all same width."""
    # Fixed width so every box is identical (half terminal minus padding)
    box_width = max(35, (console.width - 4) // 2)
    panels = []
    for i, opt in enumerate(options):
        panels.append(
            Panel(
                opt,
                title=f"[bold]Option {i + 1}[/]",
                border_style="blue",
                width=box_width,
            )
        )
    for i in range(0, len(panels), 2):
        row = panels[i : i + 2]
        if len(row) == 2:
            console.print(Columns(row, equal=True, expand=False))
        else:
            console.print(row[0])
    console.print()


def run_ideation():
    """Run the conversational ideation flow until user approves."""
    messages = []
    memory_ctx = get_memory_context() if memory_available() else ""
    conversation_id = start_conversation()

    greeting = (
        "[bold]European Feed[/] — Carousel idea generator\n\n"
        "Share an idea, topic, or just a vibe. I'll help refine it.\n"
        "When I suggest options, pick by number [green]1-X[/], type [green]regenerate[/], or add your own.\n"
        "When we've got something solid, say [green]approve[/] or [green]ready[/] to generate the post."
    )
    if memory_ctx:
        greeting += "\n\n[dim]Using memory from past sessions.[/]"
    console.print(Panel(greeting, title="👋 Hi", border_style="blue"))

    while True:
        user_input = Prompt.ask("\n[bold cyan]You[/]")
        if not user_input.strip():
            continue

        # Check for approval
        approval_words = ["approve", "ready", "yes", "go", "generate", "that works", "sounds good"]
        if user_input.strip().lower() in approval_words or any(
            w in user_input.lower() for w in ["approve", "ready", "let's go", "do it"]
        ):
            # Use the conversation context as the topic
            if messages:
                topic_prompt = (
                    "Based on our conversation, write a single clear topic/summary "
                    "for the carousel post (one sentence, specific). Output ONLY that sentence, nothing else."
                )
                messages_for_summary = messages + [
                    {"role": "user", "content": topic_prompt}
                ]
                console.print()
                topic = _run_with_typing_indicator(
                    "Summarizing topic",
                    chat_ideate,
                    messages_for_summary,
                    memory_ctx,
                ).strip().strip('"')
            else:
                topic = Prompt.ask("[cyan]What's the topic?[/] (quick summary)")
            return topic

        messages.append({"role": "user", "content": user_input})
        if conversation_id:
            save_message(conversation_id, "user", user_input)

        console.print()
        reply = _run_with_typing_indicator(
            "European Feed is thinking",
            chat_ideate,
            messages,
            memory_ctx,
        )
        intro, options = _parse_numbered_options(reply)

        if options:
            # Display intro + option boxes
            console.print()
            if intro:
                console.print(Markdown(f"**European Feed:** {intro}"))
                console.print()
            _display_options_boxes(options)
            choice_prompt = (
                f"[cyan]Pick [bold]1-{len(options)}[/], type [bold]regenerate[/] for new options, "
                "or add your own:[/]"
            )
            while True:
                choice = Prompt.ask(choice_prompt).strip()
                if not choice:
                    continue
                if choice.lower() in ("regenerate", "again", "new", "more"):
                    # Add exchange and get new options
                    messages.append({"role": "assistant", "content": reply})
                    if conversation_id:
                        save_message(conversation_id, "assistant", reply)
                    messages.append({
                        "role": "user",
                        "content": "Could you suggest different options?",
                    })
                    if conversation_id:
                        save_message(conversation_id, "user", "Could you suggest different options?")
                    console.print()
                    reply = _run_with_typing_indicator(
                        "European Feed is thinking",
                        chat_ideate,
                        messages,
                        memory_ctx,
                    )
                    intro, options = _parse_numbered_options(reply)
                    if options:
                        if intro:
                            console.print(Markdown(f"**European Feed:** {intro}"))
                            console.print()
                        _display_options_boxes(options)
                        continue
                    break
                match = re.match(r"^(\d+)$", choice)
                if match:
                    n = int(match.group(1))
                    if 1 <= n <= len(options):
                        selected = options[n - 1]
                        user_msg = f"I'll go with option {n}: {selected}"
                        messages.append({"role": "assistant", "content": reply})
                        if conversation_id:
                            save_message(conversation_id, "assistant", reply)
                        messages.append({"role": "user", "content": user_msg})
                        if conversation_id:
                            save_message(conversation_id, "user", user_msg)
                        # Get AI follow-up
                        console.print()
                        reply = _run_with_typing_indicator(
                            "European Feed is thinking",
                            chat_ideate,
                            messages,
                            memory_ctx,
                        )
                        messages.append({"role": "assistant", "content": reply})
                        if conversation_id:
                            save_message(conversation_id, "assistant", reply)
                        intro, options = _parse_numbered_options(reply)
                        if not options:
                            break
                        if intro:
                            console.print(Markdown(f"**European Feed:** {intro}"))
                            console.print()
                        _display_options_boxes(options)
                        continue
                # Custom input - treat as normal message, get new reply
                messages.append({"role": "assistant", "content": reply})
                if conversation_id:
                    save_message(conversation_id, "assistant", reply)
                messages.append({"role": "user", "content": choice})
                if conversation_id:
                    save_message(conversation_id, "user", choice)
                console.print()
                reply = _run_with_typing_indicator(
                    "European Feed is thinking",
                    chat_ideate,
                    messages,
                    memory_ctx,
                )
                messages.append({"role": "assistant", "content": reply})
                if conversation_id:
                    save_message(conversation_id, "assistant", reply)
                break

            # If we broke from regenerate with no options, add the new reply
            if choice and choice.lower() in ("regenerate", "again", "new", "more"):
                messages.append({"role": "assistant", "content": reply})
                if conversation_id:
                    save_message(conversation_id, "assistant", reply)
        else:
            messages.append({"role": "assistant", "content": reply})
            if conversation_id:
                save_message(conversation_id, "assistant", reply)

        console.print()
        console.print(Markdown(f"**European Feed:** {reply}"))
        console.print(Rule(style="dim"))


def display_carousel(carousel: dict):
    """Pretty-print the carousel in the terminal."""
    hook = carousel.get("hook", "")
    slides = carousel.get("content_slides", [])
    cta = carousel.get("cta", "")

    lines = [
        f"[bold yellow]Hook:[/] {hook}",
        "",
        *[f"[dim]Slide {i+2}:[/] {s}" for i, s in enumerate(slides)],
        "",
        f"[bold green]CTA:[/] {cta}",
    ]
    console.print(Panel("\n".join(lines), title="📱 Carousel", border_style="green"))


def main():
    try:
        topic = run_ideation()
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/]")
        sys.exit(0)

    console.print(f"\n[green]Generating post for:[/] {topic}\n")

    try:
        carousel = _run_with_typing_indicator(
            "Generating carousel",
            generate_carousel,
            topic,
        )
    except Exception as e:
        console.print(f"[red]Failed to generate:[/] {e}")
        sys.exit(1)

    display_carousel(carousel)

    # Save to memory for future sessions
    if memory_available():
        add_memory_fact(f"Generated carousel: {topic}")

    # Push to Google Sheets
    try:
        append_carousel(carousel)
        console.print("\n[green]✓ Saved to Google Sheets[/]")
    except FileNotFoundError as e:
        console.print(f"\n[yellow]⚠ Google Sheets not configured:[/] {e}")
    except Exception as e:
        console.print(f"\n[yellow]⚠ Could not save to Sheets:[/] {e}")

    console.print("\n[dim]Done. Run again for another idea.[/]")


if __name__ == "__main__":
    main()
