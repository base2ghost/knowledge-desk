export function createNote(notes, title = "Untitled note", content = "") {
    const id = Math.max(0, ...notes.map(note => note.id)) + 1;

    const note = {
        id,
        title,
        content,
    };

    return [...notes, note];
}


export function updateNote(notes, id, changes) {
    return notes.map(note =>
        note.id === id
            ? { ...note, ...changes }
            : note
    );
}


export function deleteNote(notes, id) {
    return notes.filter(note => note.id !== id);
}


/**
 * Filter notes by their text, included tag IDs, and excluded tag IDs.
 * Included tags use OR matching: a note needs at least one included tag.
 * Any excluded tag removes a note from the result.
 */
export function filterNotes(
    notes,
    query = "",
    includedTagIds = [],
    excludedTagIds = []
) {
    const search = String(query ?? "").trim().toLowerCase();
    const included = new Set([...includedTagIds].map(String));
    const excluded = new Set([...excludedTagIds].map(String));

    return notes.filter(note => {
        const tags = Array.isArray(note.tags) ? note.tags : [];
        const noteTagIds = new Set(tags.map(tag => String(tag.id)));

        if (
            included.size > 0 &&
            ![...included].some(tagId => noteTagIds.has(tagId))
        ) {
            return false;
        }

        if ([...excluded].some(tagId => noteTagIds.has(tagId))) {
            return false;
        }

        if (!search) {
            return true;
        }

        const searchableText = [
            note.title,
            note.content,
            ...tags.map(tag => tag.name)
        ].join(" ").toLowerCase();

        return searchableText.includes(search);
    });
}


export function searchNotes(notes, query) {
    return filterNotes(notes, query);
}
