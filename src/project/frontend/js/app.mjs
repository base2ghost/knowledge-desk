
import {
    getNotes,
    createNote,
    updateNote,
    deleteNote,
    getNoteTags,
    addTagToNote,
    removeTagFromNote
} from "./api.mjs";


// --------------------------------------------------
// DOM ELEMENTS
// --------------------------------------------------

function findElement(...selectors) {
    for (const selector of selectors) {
        const element = document.querySelector(selector);

        if (element) {
            return element;
        }
    }

    return null;
}

const notesList = findElement(
    "#notes-list",
    "#note-list",
    ".notes-list",
    ".note-list"
);

const newNoteButton = findElement(
    "#new-note",
    "#new-note-button",
    ".new-note-button"
);

const searchInput = findElement(
    "#search-input",
    "#search-notes",
    "#search"
);

const noteForm = findElement("#note-form");

const titleInput = findElement(
    "#note-title",
    "#title"
);

const contentInput = findElement(
    "#note-content",
    "#content"
);

const noteTags = findElement("#note-tags");
const tagInput = findElement("#tag-input");
const addTagButton = findElement("#add-tag");

const saveButton = findElement("#save-note");

const deleteButton = findElement(
    "#delete-note",
    "#delete-button"
);

const editor = findElement(
    "#editor",
    ".editor"
);

const emptyState = findElement(
    "#empty-state",
    ".empty-state"
);


// --------------------------------------------------
// APPLICATION STATE
// --------------------------------------------------

let notes = [];

let selectedNoteId = null;

let isNewNote = false;
let isDirty = false;
let isLoading = false;

let selectedTags = [];


// --------------------------------------------------
// STATUS
// --------------------------------------------------

let statusElement = findElement(
    "#note-status",
    "#save-status",
    "#editor-status"
);

if (!statusElement && editor) {
    statusElement = document.createElement("div");
    statusElement.id = "save-status";
    statusElement.className = "save-status";

    editor.prepend(statusElement);
}

function setStatus(message, state = "normal") {
    if (!statusElement) return;

    statusElement.textContent = message;
    statusElement.dataset.state = state;
}

// --------------------------------------------------
// THEME
// --------------------------------------------------

const themeToggle = document.querySelector("#theme-toggle");

function setTheme(theme) {
    document.documentElement.dataset.theme = theme;

    const darkMode = theme === "dark";

    if (themeToggle) {
        themeToggle.textContent = darkMode ? "☀" : "☾";

        themeToggle.setAttribute(
            "aria-label",
            darkMode ? "Switch to light mode" : "Switch to dark mode"
        );
    }

    localStorage.setItem("knowledge-desk-theme", theme);
}

const savedTheme = localStorage.getItem("knowledge-desk-theme");

setTheme(savedTheme === "dark" ? "dark" : "light");

themeToggle?.addEventListener("click", () => {
    const currentTheme = document.documentElement.dataset.theme;

    setTheme(currentTheme === "dark" ? "light" : "dark");
});

// --------------------------------------------------
// RESPONSE HANDLING
// --------------------------------------------------

function normalizeNotes(response) {
    if (Array.isArray(response)) {
        return response;
    }

    if (Array.isArray(response?.notes)) {
        return response.notes;
    }

    if (Array.isArray(response?.items)) {
        return response.items;
    }

    if (Array.isArray(response?.data)) {
        return response.data;
    }

    throw new Error("The API returned an unexpected notes response.");
}

function normalizeNote(response) {
    const note = response?.note ?? response?.data ?? response;

    if (!note || note.id === undefined || note.id === null) {
        throw new Error("The API returned a note without an ID.");
    }

    return note;
}


// --------------------------------------------------
// NOTES LIST
// --------------------------------------------------

function renderNotes() {
    if (!notesList) return;

    notesList.replaceChildren();

    const noteCount = document.querySelector("#note-count");

    if (noteCount) {
        noteCount.textContent = notes.length;
    }

    const query = searchInput?.value.trim().toLowerCase() ?? "";

    const filteredNotes = notes.filter(note => {
        return (
            note.title?.toLowerCase().includes(query) ||
            note.content?.toLowerCase().includes(query)
        );
    });

    for (const note of filteredNotes) {
        const button = document.createElement("button");

        button.type = "button";
        button.className = "note-item";

        if (note.id === selectedNoteId) {
            button.classList.add("active");
        }

        const title = document.createElement("span");
        title.className = "note-item-title";
        title.textContent = note.title || "Untitled";

        const preview = document.createElement("span");
        preview.className = "note-item-preview";
        preview.textContent = note.content || "";

        button.append(title, preview);

        button.addEventListener("click", () => {
            selectNote(note.id);
        });

        notesList.append(button);
    }
}


// --------------------------------------------------
// NOTE TAGS
// --------------------------------------------------

function renderTags() {
    if (!noteTags) return;

    noteTags.replaceChildren();

    for (const tag of selectedTags) {
        const chip = document.createElement("span");
        chip.className = "tag-chip";

        const name = document.createElement("span");
        name.textContent = tag.name;

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "tag-remove";
        removeButton.textContent = "×";
        removeButton.setAttribute(
            "aria-label",
            `Remove ${tag.name} tag`
        );

        removeButton.addEventListener("click", () => {
            removeCurrentTag(tag.id);
        });

        chip.append(name, removeButton);
        noteTags.append(chip);
    }
}


// --------------------------------------------------
// EDITOR
// --------------------------------------------------

function renderEditor() {
    const selectedNote = notes.find(
        note => note.id === selectedNoteId
    );

    const hasSelection = isNewNote || Boolean(selectedNote);

    if (editor) {
        editor.hidden = !hasSelection;
    }

    if (emptyState) {
        emptyState.hidden = hasSelection;
    }

    if (!hasSelection) {
        return;
    }

    if (isNewNote) {
        titleInput.value = "";
        contentInput.value = "";
        setStatus("New note", "dirty");
    } else {
        titleInput.value = selectedNote.title ?? "";
        contentInput.value = selectedNote.content ?? "";

        setStatus("Saved", "saved");
    }

    if (deleteButton) {
        deleteButton.hidden = isNewNote;
    }

    if (tagInput) {
        tagInput.disabled = isNewNote;
        tagInput.placeholder = isNewNote
            ? "Save the note before adding tags..."
            : "Add a tag...";
    }

    if (addTagButton) {
        addTagButton.disabled = isNewNote;
    }

    renderTags();

    isDirty = false;
}

function render() {
    renderNotes();
    renderEditor();
}


// --------------------------------------------------
// UNSAVED CHANGES
// --------------------------------------------------

function canLeaveEditor() {
    if (!isDirty) {
        return true;
    }

    return window.confirm(
        "You have unsaved changes. Discard them?"
    );
}

function markDirty() {
    isDirty = true;

    setStatus("Unsaved changes", "dirty");
}


// --------------------------------------------------
// SELECT NOTE
// --------------------------------------------------

function selectNote(noteId) {
    if (!canLeaveEditor()) {
        return;
    }

    selectedNoteId = noteId;
    isNewNote = false;
    selectedTags = [];

    render();
    loadNoteTags(noteId);
}


// --------------------------------------------------
// DESELECT NOTE
// --------------------------------------------------

function deselectNote() {
    if (!canLeaveEditor()) {
        return;
    }

    selectedNoteId = null;
    isNewNote = false;
    selectedTags = [];
    isDirty = false;

    render();
}


// --------------------------------------------------
// NEW NOTE
// --------------------------------------------------

function startNewNote() {
    if (!canLeaveEditor()) {
        return;
    }

    selectedNoteId = null;
    isNewNote = true;
    selectedTags = [];

    render();
    titleInput?.focus();
}


async function loadNoteTags(noteId) {
    try {
        const tags = await getNoteTags(noteId);

        // Ignore an older response if the user selected another note.
        if (selectedNoteId !== noteId || isNewNote) {
            return;
        }

        selectedTags = tags;
        renderTags();

    } catch (error) {
        if (selectedNoteId !== noteId || isNewNote) {
            return;
        }

        console.error("Failed to load note tags:", error);

        setStatus(
            `Could not load tags: ${error.message}`,
            "error"
        );
    }
}


// --------------------------------------------------
// LOAD NOTES
// --------------------------------------------------

async function loadNotes() {
    if (isLoading) return;

    isLoading = true;

    setStatus("Loading notes...", "loading");

    try {
        const response = await getNotes();

        notes = normalizeNotes(response);

        // Loading the notes list must not implicitly open a note.
        // The user selects a note explicitly.
        selectedNoteId = null;
        isNewNote = false;
        selectedTags = [];

        render();

        if (selectedNoteId !== null) {
            await loadNoteTags(selectedNoteId);
        }

        if (notes.length === 0) {
            setStatus("No notes yet", "normal");
        }

    } catch (error) {
        console.error("Failed to load notes:", error);

        setStatus(
            `Could not load notes: ${error.message}`,
            "error"
        );

    } finally {
        isLoading = false;
    }
}


// --------------------------------------------------
// SAVE NOTE
// --------------------------------------------------

async function saveCurrentNote() {
    const title = titleInput.value.trim();
    const content = contentInput.value;

    if (!title) {
        setStatus("A title is required.", "error");
        titleInput.focus();
        return;
    }

    if (!isNewNote && selectedNoteId === null) {
        setStatus("No note selected.", "error");
        return;
    }

    if (saveButton) {
        saveButton.disabled = true;
    }

    try {
        let savedNote;

        if (isNewNote) {
            const response = await createNote({
                title,
                content
            });

            savedNote = normalizeNote(response);

            notes.unshift(savedNote);

        } else {
            const response = await updateNote(
                selectedNoteId,
                {
                    title,
                    content
                }
            );

            savedNote = normalizeNote(response);

            const index = notes.findIndex(
                note => note.id === selectedNoteId
            );

            if (index !== -1) {
                notes[index] = savedNote;
            }
        }

        selectedNoteId = savedNote.id;
        isNewNote = false;
        isDirty = false;

        renderNotes();
        renderEditor();

        setStatus("Saved successfully", "saved");

        saveButton?.classList.add("save-success");

        window.setTimeout(() => {
            saveButton?.classList.remove("save-success");
        }, 600);

    } catch (error) {
        console.error("Failed to save note:", error);

        setStatus(
            `Save failed: ${error.message}`,
            "error"
        );

    } finally {
        if (saveButton) {
            saveButton.disabled = false;
        }
    }
}


// --------------------------------------------------
// ADD / REMOVE TAGS
// --------------------------------------------------

async function addCurrentTag() {
    const name = tagInput?.value.trim();

    if (!name) {
        setStatus("Enter a tag name.", "error");
        tagInput?.focus();
        return;
    }

    if (isNewNote || selectedNoteId === null) {
        setStatus("Save the note before adding tags.", "error");
        return;
    }

    const noteId = selectedNoteId;

    if (addTagButton) {
        addTagButton.disabled = true;
    }

    try {
        const tag = await addTagToNote(noteId, name);

        if (selectedNoteId !== noteId || isNewNote) {
            return;
        }

        if (!selectedTags.some(item => item.id === tag.id)) {
            selectedTags.push(tag);
            selectedTags.sort((a, b) =>
                a.name.localeCompare(b.name)
            );
        }

        if (tagInput) {
            tagInput.value = "";
        }

        renderTags();
        setStatus("Tag added", "saved");

    } catch (error) {
        console.error("Failed to add tag:", error);

        setStatus(
            `Could not add tag: ${error.message}`,
            "error"
        );

    } finally {
        if (addTagButton) {
            addTagButton.disabled = isNewNote || selectedNoteId === null;
        }
    }
}


async function removeCurrentTag(tagId) {
    if (selectedNoteId === null || isNewNote) {
        return;
    }

    const noteId = selectedNoteId;

    try {
        await removeTagFromNote(noteId, tagId);

        if (selectedNoteId !== noteId || isNewNote) {
            return;
        }

        selectedTags = selectedTags.filter(
            tag => tag.id !== tagId
        );

        renderTags();
        setStatus("Tag removed", "saved");

    } catch (error) {
        console.error("Failed to remove tag:", error);

        setStatus(
            `Could not remove tag: ${error.message}`,
            "error"
        );
    }
}


// --------------------------------------------------
// DELETE NOTE
// --------------------------------------------------

async function deleteCurrentNote() {
    if (isNewNote || selectedNoteId === null) {
        return;
    }

    const confirmed = window.confirm(
        "Are you sure you want to delete this note?"
    );

    if (!confirmed) return;

    if (deleteButton) {
        deleteButton.disabled = true;
    }

    try {
        await deleteNote(selectedNoteId);

        notes = notes.filter(
            note => note.id !== selectedNoteId
        );

        // Do not automatically open another note after deletion.
        selectedNoteId = null;
        isNewNote = false;
        isDirty = false;
        selectedTags = [];

        render();

        setStatus("Note deleted", "saved");

    } catch (error) {
        console.error("Failed to delete note:", error);

        setStatus(
            `Delete failed: ${error.message}`,
            "error"
        );

    } finally {
        if (deleteButton) {
            deleteButton.disabled = false;
        }
    }
}


// --------------------------------------------------
// EVENT LISTENERS
// --------------------------------------------------

noteForm?.addEventListener("submit", event => {
    event.preventDefault();
    saveCurrentNote();
});

newNoteButton?.addEventListener("click", startNewNote);

// Escape closes the current editor without changing the note list.
// The existing unsaved-changes confirmation is respected.
window.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.defaultPrevented) {
        return;
    }

    // Preserve Escape's native behavior in the sidebar search and tag input.
    if (
        event.target instanceof Element &&
        event.target.closest("#search, #search-input, #search-notes, #tag-input")
    ) {
        return;
    }

    if (selectedNoteId !== null || isNewNote) {
        event.preventDefault();
        deselectNote();
    }
});

deleteButton?.addEventListener(
    "click",
    deleteCurrentNote
);

searchInput?.addEventListener("input", renderNotes);

titleInput?.addEventListener("input", markDirty);

contentInput?.addEventListener("input", markDirty);

addTagButton?.addEventListener("click", addCurrentTag);

tagInput?.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        event.preventDefault();
        addCurrentTag();
    }
});

window.addEventListener("beforeunload", event => {
    if (!isDirty) return;

    event.preventDefault();
    event.returnValue = "";
});


// --------------------------------------------------
// APPLICATION STARTUP
// --------------------------------------------------

if (!notesList || !noteForm || !titleInput || !contentInput) {
    console.error(
        "Knowledge Desk could not initialize: required HTML elements are missing."
    );
} else {
    loadNotes();
}
