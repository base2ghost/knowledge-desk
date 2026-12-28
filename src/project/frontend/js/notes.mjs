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


export function searchNotes(notes, query) {

    const search = query.toLowerCase();

    return notes.filter(note =>
        note.title.toLowerCase().includes(search) ||
        note.content.toLowerCase().includes(search)
    );

}