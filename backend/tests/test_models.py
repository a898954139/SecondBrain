"""Tests for database models."""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Note, NoteLink, NoteTag, Tag


@pytest.mark.asyncio
async def test_create_note(db_session: AsyncSession):
    """Test creating a note."""
    note = Note(
        title="Test Note",
        file_path="test/test-note.md",
        source_type="url",
        source_url="https://example.com",
    )
    db_session.add(note)
    await db_session.flush()

    assert note.id is not None
    assert note.title == "Test Note"
    assert note.processing_status == "completed"


@pytest.mark.asyncio
async def test_create_tag(db_session: AsyncSession):
    """Test creating a tag."""
    tag = Tag(name="python", category="programming")
    db_session.add(tag)
    await db_session.flush()

    assert tag.id is not None
    assert tag.name == "python"


@pytest.mark.asyncio
async def test_note_tag_relationship(db_session: AsyncSession):
    """Test note-tag relationship."""
    note = Note(title="Test Note", file_path="test/test-note.md")
    tag = Tag(name="python")
    db_session.add_all([note, tag])
    await db_session.flush()

    # Create relationship
    note_tag = NoteTag(note_id=note.id, tag_id=tag.id)
    db_session.add(note_tag)
    await db_session.flush()

    # Refresh to load relationships
    await db_session.refresh(note, ["tags"])
    assert len(note.tags) == 1
    assert note.tags[0].name == "python"


@pytest.mark.asyncio
async def test_note_link_relationship(db_session: AsyncSession):
    """Test note-note link relationship."""
    note1 = Note(title="Note 1", file_path="test/note1.md")
    note2 = Note(title="Note 2", file_path="test/note2.md")
    db_session.add_all([note1, note2])
    await db_session.flush()

    # Create link
    link = NoteLink(
        source_note_id=note1.id,
        target_note_id=note2.id,
        link_type="related",
        similarity_score=0.85,
    )
    db_session.add(link)
    await db_session.flush()

    # Refresh to load relationships
    await db_session.refresh(note1, ["outgoing_links"])
    assert len(note1.outgoing_links) == 1
    assert note1.outgoing_links[0].similarity_score == 0.85


@pytest.mark.asyncio
async def test_unique_file_path(db_session: AsyncSession):
    """Test that file_path must be unique."""
    note1 = Note(title="Note 1", file_path="test/same-path.md")
    note2 = Note(title="Note 2", file_path="test/same-path.md")
    db_session.add_all([note1, note2])

    with pytest.raises(Exception):  # IntegrityError
        await db_session.flush()


@pytest.mark.asyncio
async def test_cascade_delete_note(db_session: AsyncSession):
    """Test that deleting a note cascades to note_tags and note_links."""
    note1 = Note(title="Note 1", file_path="test/note1.md")
    note2 = Note(title="Note 2", file_path="test/note2.md")
    tag = Tag(name="python")
    db_session.add_all([note1, note2, tag])
    await db_session.flush()

    # Create relationships
    note_tag = NoteTag(note_id=note1.id, tag_id=tag.id)
    link = NoteLink(source_note_id=note1.id, target_note_id=note2.id)
    db_session.add_all([note_tag, link])
    await db_session.flush()

    # Delete note1
    await db_session.delete(note1)
    await db_session.flush()

    # Verify cascade
    result = await db_session.execute(select(NoteTag))
    assert len(result.scalars().all()) == 0

    result = await db_session.execute(select(NoteLink))
    assert len(result.scalars().all()) == 0
