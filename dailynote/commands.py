# dailynote/commands.py
from datetime import datetime, timedelta
from typing import List, Optional
import typer
from rich.console import Console
from rich.table import Table
from rich import print as rprint
from sqlalchemy import func
from .db import init_db, get_session
from .models import Note

app = typer.Typer()
console = Console()

# ── Вспомогательные функции ──────────────────────────────
def _format_tags(tags: List[str]) -> str:
    """Список тегов -> строка через запятую."""
    return ",".join(tag.strip().lower() for tag in tags if tag.strip())

def _note_to_row(note: Note) -> List[str]:
    """Нормализованная строка для таблицы Rich."""
    content_preview = (note.content[:60] + "…") if len(note.content) > 60 else note.content
    tags = note.tags if note.tags else "—"
    return [
        str(note.id),                                      # int -> str
        note.created_at.strftime("%Y-%m-%d %H:%M"),
        tags,
        content_preview
    ]

def _search_notes(query: str, tags_only: bool = False):
    """Простой полнотекстовый поиск: по содержимому и тегам (LIKE)."""
    with next(get_session()) as db:
        if tags_only:
            return db.query(Note).filter(Note.tags.contains(query)).all()
        return db.query(Note).filter(
            (Note.content.contains(query)) | (Note.tags.contains(query))
        ).all()

# ── CLI команды ───────────────────────────────────────────
@app.command()
def add(content: str, tags: Optional[List[str]] = typer.Option(None, "--tag", "-t")):
    """Добавить заметку с опциональными тегами."""
    init_db()
    tag_string = _format_tags(tags) if tags else ""
    with next(get_session()) as db:
        note = Note(content=content, tags=tag_string)
        db.add(note)
        db.commit()
        rprint(f"[green]✓[/green] Заметка #{note.id} сохранена.")

@app.command()
def list(
    tag: Optional[str] = typer.Option(None, "--tag", "-t", help="Фильтр по тегу"),
    days: Optional[int] = typer.Option(None, "--days", "-d", help="Показать заметки за последние N дней"),
):
    """Показать список заметок с красивой таблицей."""
    init_db()
    with next(get_session()) as db:
        query = db.query(Note)
        if tag:
            query = query.filter(Note.tags.contains(tag.strip().lower()))
        if days:
            since = datetime.now() - timedelta(days=days)
            query = query.filter(Note.created_at >= since)
        notes = query.order_by(Note.created_at.desc()).all()

    if not notes:
        rprint("[yellow]Заметок не найдено.[/yellow]")
        return

    table = Table(title="Заметки", show_header=True, header_style="bold magenta")
    table.add_column("ID", justify="right")
    table.add_column("Дата", style="dim")
    table.add_column("Теги", style="cyan")
    table.add_column("Содержание", max_width=60)

    for note in notes:
        table.add_row(*_note_to_row(note))
    console.print(table)

@app.command()
def search(query: str, tags_only: bool = typer.Option(False, "--tags-only", help="Искать только по тегам")):
    """Полнотекстовый поиск по заметкам."""
    init_db()
    notes = _search_notes(query, tags_only)
    if not notes:
        rprint("[yellow]Ничего не найдено.[/yellow]")
        return

    table = Table(title=f"Результаты поиска: '{query}'")
    table.add_column("ID", justify="right")
    table.add_column("Дата", style="dim")
    table.add_column("Теги", style="cyan")
    table.add_column("Контент", max_width=60)

    for note in notes:
        table.add_row(*_note_to_row(note))
    console.print(table)

@app.command()
def export(output: str = typer.Option("digest.md", "--out", "-o")):
    """Экспортировать все заметки в Markdown-дайджест, сгруппировав по дням."""
    init_db()
    with next(get_session()) as db:
        notes = db.query(Note).order_by(Note.created_at.desc()).all()

    if not notes:
        rprint("[yellow]Нет заметок для экспорта.[/yellow]")
        return

    # Группировка по датам (ключ — строка даты)
    by_date = {}
    for note in notes:
        day_key = note.created_at.strftime("%Y-%m-%d")
        by_date.setdefault(day_key, []).append(note)

    md_lines = [f"# Daily Digest (сгенерирован {datetime.now().strftime('%Y-%m-%d %H:%M')})\n"]
    for day, day_notes in sorted(by_date.items(), reverse=True):
        md_lines.append(f"## {day}\n")
        for note in day_notes:
            tags_str = f" `{note.tags}`" if note.tags else ""
            md_lines.append(f"- (ID {note.id}){tags_str}\n")
            # Экранируем возможные символы Markdown внутри контента
            content_escaped = note.content.replace("```", "'''")
            md_lines.append(f"  {content_escaped}\n")
        md_lines.append("")  # пустая строка между днями

    with open(output, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    rprint(f"[green]✓[/green] Дайджест сохранён в [bold]{output}[/bold]")