import {
    getNotes,
    createNote,
    updateNote,
    deleteNote,
    getTags,
    addTagToNote,
    removeTagFromNote,
    deleteTag
} from "./api.mjs";

import { filterNotes } from "./notes.mjs";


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

const notesList = findElement("#notes-list", "#note-list", ".notes-list", ".note-list");
const newNoteButton = findElement("#new-note", "#new-note-button", ".new-note-button");
const searchInput = findElement("#search-input", "#search-notes", "#search");
const noteCount = findElement("#note-count");
const sortBySelect = findElement("#notes-sort-by");
const sortOrderButton = findElement("#notes-sort-order");
const tagFilters = findElement("#tag-filters");
const noteForm = findElement("#note-form");
const titleInput = findElement("#note-title", "#title");
const contentInput = findElement("#note-content", "#content");
const noteTags = findElement("#note-tags");
const addTagButton = findElement("#add-tag");
const tagPopover = findElement("#tag-popover");
const availableTags = findElement("#available-tags");
const tagInput = findElement("#tag-input");
const createTagButton = findElement("#create-tag");
const saveButton = findElement("#save-note");
const deleteButton = findElement("#delete-note", "#delete-button");
const editor = findElement("#editor", ".editor");
const emptyState = findElement("#empty-state", ".empty-state");
const statusElement = findElement("#note-status", "#save-status", "#editor-status");
const themeToggle = findElement("#theme-toggle");


// --------------------------------------------------
// APPLICATION STATE
// --------------------------------------------------

let notes = [];
let allTags = [];
let selectedNoteId = null;
let isNewNote = false;
let isDirty = false;
let isLoading = false;
let isSaving = false;
let selectedTags = [];
let isTagPopoverOpen = false;
let sortBy = "updated_at";
let sortOrder = "desc";

// A left-click includes a tag; a right-click excludes it.
const includedTagIds = new Set();
const excludedTagIds = new Set();


// --------------------------------------------------
// STATUS AND NORMALIZATION
// --------------------------------------------------

function setStatus(message, state = "normal") {
    if (!statusElement) return;

    statusElement.textContent = message;
    statusElement.dataset.state = state;
}

function normalizeCollection(response, collectionName, description) {
    if (Array.isArray(response)) {
        return response;
    }

    if (Array.isArray(response?.[collectionName])) {
        return response[collectionName];
    }

    if (Array.isArray(response?.items)) {
        return response.items;
    }

    if (Array.isArray(response?.data)) {
        return response.data;
    }

    throw new Error(`The API returned an unexpected ${description} response.`);
}

function normalizeNotes(response) {
    return normalizeCollection(response, "notes", "notes");
}

function normalizeTags(response) {
    return normalizeCollection(response, "tags", "tags");
}

function normalizeNote(response) {
    const note = response?.note ?? response?.data ?? response;

    if (!note || note.id === undefined || note.id === null) {
        throw new Error("The API returned a note without an ID.");
    }

    return note;
}

function mergeTags(...tagGroups) {
    const uniqueTags = new Map();

    for (const group of tagGroups) {
        for (const tag of group ?? []) {
            if (tag?.id === undefined || tag?.id === null || !tag?.name) {
                continue;
            }

            uniqueTags.set(String(tag.id), tag);
        }
    }

    return [...uniqueTags.values()].sort((first, second) =>
        first.name.localeCompare(second.name, undefined, { sensitivity: "base" })
    );
}

function updateTagCatalog() {
    allTags = mergeTags(allTags, ...notes.map(note => note.tags ?? []));
}


// --------------------------------------------------
// THEME
// --------------------------------------------------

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

    try {
        localStorage.setItem("knowledge-desk-theme", theme);
    } catch (error) {
        console.warn("The selected theme could not be saved:", error);
    }
}

let savedTheme = "light";

try {
    savedTheme = localStorage.getItem("knowledge-desk-theme") ?? "light";
} catch (error) {
    console.warn("The saved theme could not be read:", error);
}

setTheme(savedTheme === "dark" ? "dark" : "light");

themeToggle?.addEventListener("click", () => {
    const currentTheme = document.documentElement.dataset.theme;
    setTheme(currentTheme === "dark" ? "light" : "dark");
});


// --------------------------------------------------
// SIDEBAR TAG FILTERS AND NOTES LIST
// --------------------------------------------------

function renderTagFilters() {
    if (!tagFilters) return;

    tagFilters.replaceChildren();

    for (const tag of allTags) {
        const tagId = String(tag.id);
        const isIncluded = includedTagIds.has(tagId);
        const isExcluded = excludedTagIds.has(tagId);
        const item = document.createElement("span");
        item.className = "tag-filter-item";

        const button = document.createElement("button");
        button.type = "button";
        button.className = "tag-filter-chip";
        button.textContent = tag.name;
        button.dataset.tagId = tagId;
        button.dataset.filterState = isIncluded ? "included" : isExcluded ? "excluded" : "none";
        button.setAttribute("aria-pressed", String(isIncluded || isExcluded));
        button.setAttribute("aria-label", `${tag.name}: ${isIncluded ? "included" : isExcluded ? "excluded" : "not filtered"}`);
        button.title = "Click to include; right-click to exclude";
        button.addEventListener("click", () => {
            if (window.matchMedia("(max-width: 700px)").matches) {
                cycleMobileTagFilter(tagId);
            } else {
                toggleTagFilter(tagId, "include");
            }
        });
        button.addEventListener("contextmenu", event => {
            event.preventDefault();
            toggleTagFilter(tagId, "exclude");
        });

        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "tag-filter-delete";
        remove.textContent = "×";
        remove.setAttribute("aria-label", `Delete tag ${tag.name} everywhere`);
        remove.title = `Delete ${tag.name} from all notes`;
        remove.addEventListener("click", event => {
            event.stopPropagation();
            deleteTagGlobally(tag);
        });

        item.append(button, remove);
        tagFilters.append(item);
    }
}

function cycleMobileTagFilter(tagId) {
    if (includedTagIds.has(tagId)) {
        includedTagIds.delete(tagId);
        excludedTagIds.add(tagId);
    } else if (excludedTagIds.has(tagId)) {
        excludedTagIds.delete(tagId);
    } else {
        includedTagIds.add(tagId);
    }
    renderTagFilters();
    renderNotes();
}

async function deleteTagGlobally(tag) {
    const confirmed = window.confirm(
        `Delete the tag “${tag.name}” everywhere?\n\nIt will be removed from every note and cannot be undone.`
    );
    if (!confirmed) return;

    try {
        await deleteTag(tag.id);
        const tagId = String(tag.id);
        allTags = allTags.filter(item => String(item.id) !== tagId);
        notes = notes.map(note => ({
            ...note,
            tags: (note.tags ?? []).filter(item => String(item.id) !== tagId)
        }));
        selectedTags = selectedTags.filter(item => String(item.id) !== tagId);
        includedTagIds.delete(tagId);
        excludedTagIds.delete(tagId);
        render();
        setStatus(`Tag “${tag.name}” deleted everywhere`, "saved");
    } catch (error) {
        console.error("Failed to delete tag:", error);
        setStatus(`Could not delete tag: ${error.message}`, "error");
    }
}

function toggleTagFilter(tagId, mode) {
    if (mode === "exclude") {
        includedTagIds.delete(tagId);

        if (excludedTagIds.has(tagId)) {
            excludedTagIds.delete(tagId);
        } else {
            excludedTagIds.add(tagId);
        }
    } else {
        excludedTagIds.delete(tagId);

        if (includedTagIds.has(tagId)) {
            includedTagIds.delete(tagId);
        } else {
            includedTagIds.add(tagId);
        }
    }

    renderTagFilters();
    renderNotes();
}

function renderNotes() {
    if (!notesList) return;

    notesList.replaceChildren();

    const query = searchInput?.value.trim() ?? "";
    const filteredNotes = filterNotes(
        notes,
        query,
        [...includedTagIds],
        [...excludedTagIds]
    ).sort((first, second) => {
        const firstValue = Date.parse(first[sortBy] ?? "") || 0;
        const secondValue = Date.parse(second[sortBy] ?? "") || 0;
        const difference = sortOrder === "asc"
            ? firstValue - secondValue
            : secondValue - firstValue;
        return difference || Number(first.id) - Number(second.id);
    });

    if (noteCount) {
        noteCount.textContent = `${filteredNotes.length} / ${notes.length}`;
    }

    for (const note of filteredNotes) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "note-item";
        button.setAttribute("aria-pressed", String(note.id === selectedNoteId));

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

        const noteTagList = document.createElement("span");
        noteTagList.className = "note-item-tags";
        noteTagList.setAttribute("aria-label", "Note tags");

        for (const tag of note.tags ?? []) {
            const chip = document.createElement("span");
            chip.className = "note-item-tag";
            chip.textContent = tag.name;
            noteTagList.append(chip);
        }

        if (noteTagList.childElementCount > 0) {
            button.append(noteTagList);
        }

        button.addEventListener("click", () => {
            selectNote(note.id);
        });

        notesList.append(button);
    }
}


// --------------------------------------------------
// EDITOR TAGS AND TAG PICKER
// --------------------------------------------------

function renderTags() {
    if (!noteTags) return;

    noteTags.replaceChildren();

    for (const tag of selectedTags) {
        const chip = document.createElement("span");
        chip.className = "tag-chip";

        const name = document.createElement("span");
        name.className = "tag-chip-name";
        name.textContent = tag.name;

        const removeButton = document.createElement("button");
        removeButton.type = "button";
        removeButton.className = "tag-remove";
        removeButton.textContent = "×";
        removeButton.setAttribute("aria-label", `Remove ${tag.name} tag`);
        removeButton.title = `Remove ${tag.name}`;
        removeButton.addEventListener("click", () => {
            removeCurrentTag(tag.id);
        });

        chip.append(name, removeButton);
        noteTags.append(chip);
    }
}

function renderAvailableTags() {
    if (!availableTags) return;

    availableTags.replaceChildren();

    const assignedIds = new Set(selectedTags.map(tag => String(tag.id)));
    const unassignedTags = allTags.filter(tag => !assignedIds.has(String(tag.id)));

    if (unassignedTags.length === 0) {
        const emptyMessage = document.createElement("p");
        emptyMessage.className = "no-available-tags";
        emptyMessage.textContent = "No other tags available.";
        availableTags.append(emptyMessage);
        return;
    }

    for (const tag of unassignedTags) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "available-tag-option";
        button.textContent = `+ ${tag.name}`;
        button.addEventListener("click", () => {
            addCurrentTag(tag.name);
        });
        availableTags.append(button);
    }
}

function setTagPopoverOpen(open, { returnFocus = false } = {}) {
    isTagPopoverOpen = Boolean(open);

    if (tagPopover) {
        tagPopover.hidden = !isTagPopoverOpen;
    }

    if (addTagButton) {
        addTagButton.setAttribute("aria-expanded", String(isTagPopoverOpen));
    }

    if (isTagPopoverOpen) {
        renderAvailableTags();
        tagInput?.focus();
    } else if (returnFocus) {
        addTagButton?.focus();
    }
}

function toggleTagPopover() {
    if (isNewNote || selectedNoteId === null) return;
    setTagPopoverOpen(!isTagPopoverOpen);
}


// --------------------------------------------------
// EDITOR RENDERING
// --------------------------------------------------

function renderEditor() {
    const selectedNote = notes.find(note => note.id === selectedNoteId);
    const hasSelection = isNewNote || Boolean(selectedNote);

    if (editor) {
        editor.hidden = !hasSelection;
    }

    if (emptyState) {
        emptyState.hidden = hasSelection;
    }

    if (!hasSelection) {
        setTagPopoverOpen(false);
        return;
    }

    if (isNewNote) {
        titleInput.value = "";
        contentInput.value = "";
        selectedTags = [];
        setStatus("New note", "dirty");
    } else {
        titleInput.value = selectedNote.title ?? "";
        contentInput.value = selectedNote.content ?? "";
        selectedTags = selectedNote.tags ?? [];
        setStatus("Saved", "saved");
    }

    if (deleteButton) {
        deleteButton.hidden = isNewNote;
    }

    if (addTagButton) {
        addTagButton.disabled = isNewNote || selectedNoteId === null;
    }

    renderTags();
    renderAvailableTags();
    setTagPopoverOpen(false);
    isDirty = false;
}

function render() {
    renderTagFilters();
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

    return window.confirm("You have unsaved changes. Discard them?");
}

function markDirty() {
    isDirty = true;
    setStatus("Unsaved changes", "dirty");
}


// --------------------------------------------------
// SELECT / DESELECT / CREATE NOTE
// --------------------------------------------------

function selectNote(noteId) {
    if (!canLeaveEditor()) return;

    selectedNoteId = noteId;
    isNewNote = false;
    selectedTags = notes.find(note => note.id === noteId)?.tags ?? [];

    render();
}

function deselectNote() {
    if (!canLeaveEditor()) return;

    selectedNoteId = null;
    isNewNote = false;
    selectedTags = [];
    isDirty = false;
    setTagPopoverOpen(false);

    render();
}

function startNewNote() {
    if (!canLeaveEditor()) return;

    selectedNoteId = null;
    isNewNote = true;
    selectedTags = [];
    setTagPopoverOpen(false);

    render();
    titleInput?.focus();
}


// --------------------------------------------------
// LOAD NOTES AND TAG DATA
// --------------------------------------------------

async function loadNotes() {
    if (isLoading) return;

    isLoading = true;
    setStatus("Loading notes...", "loading");

    try {
        const [notesResult, tagsResult] = await Promise.allSettled([
            getNotes({ includeTags: true, sortBy, order: sortOrder }),
            getTags()
        ]);

        if (notesResult.status === "rejected") {
            throw notesResult.reason;
        }

        notes = normalizeNotes(notesResult.value).map(note => ({
            ...note,
            tags: normalizeTags(note.tags ?? [])
        }));

        // The dashboard always starts with the welcome state; loading data
        // must never implicitly select the first note.
        selectedNoteId = null;
        isNewNote = false;
        selectedTags = [];
        includedTagIds.clear();
        excludedTagIds.clear();

        if (tagsResult.status === "fulfilled") {
            allTags = normalizeTags(tagsResult.value);
        } else {
            console.warn("Could not load the tag catalog:", tagsResult.reason);
            allTags = [];
        }

        updateTagCatalog();
        render();

        if (notes.length === 0) {
            setStatus("No notes yet", "normal");
        }

    } catch (error) {
        console.error("Failed to load notes:", error);
        setStatus(`Could not load notes: ${error.message}`, "error");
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

    if (isSaving) return;

    isSaving = true;
    if (saveButton) saveButton.disabled = true;

    const creating = isNewNote;
    const noteId = selectedNoteId;

    try {
        let savedNote;

        if (creating) {
            const response = await createNote({ title, content });
            savedNote = {
                ...normalizeNote(response),
                tags: []
            };
            notes.unshift(savedNote);
        } else {
            const response = await updateNote(noteId, { title, content });
            const previousNote = notes.find(note => note.id === noteId);
            savedNote = {
                ...normalizeNote(response),
                tags: previousNote?.tags ?? selectedTags
            };

            const index = notes.findIndex(note => note.id === noteId);
            if (index !== -1) {
                notes[index] = savedNote;
            }
        }

        selectedNoteId = savedNote.id;
        isNewNote = false;
        selectedTags = savedNote.tags ?? [];
        isDirty = false;

        render();
        setStatus("Saved successfully", "saved");

        saveButton?.classList.add("save-success");
        window.setTimeout(() => {
            saveButton?.classList.remove("save-success");
        }, 600);

    } catch (error) {
        console.error("Failed to save note:", error);
        setStatus(`Save failed: ${error.message}`, "error");
    } finally {
        isSaving = false;
        if (saveButton) saveButton.disabled = false;
    }
}


// --------------------------------------------------
// ADD / REMOVE NOTE TAGS
// --------------------------------------------------

async function addCurrentTag(rawName) {
    const name = String(rawName ?? tagInput?.value ?? "").trim();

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

    if (createTagButton) createTagButton.disabled = true;
    if (addTagButton) addTagButton.disabled = true;

    try {
        const tag = await addTagToNote(noteId, name);
        const note = notes.find(item => item.id === noteId);

        if (note) {
            note.tags = mergeTags(note.tags ?? [], [tag]);
        }

        allTags = mergeTags(allTags, [tag]);

        if (selectedNoteId !== noteId || isNewNote) {
            renderTagFilters();
            renderNotes();
            return;
        }

        selectedTags = mergeTags(selectedTags, [tag]);
        if (tagInput) tagInput.value = "";

        renderTags();
        renderAvailableTags();
        renderTagFilters();
        renderNotes();
        setStatus("Tag added and assigned", "saved");

    } catch (error) {
        console.error("Failed to add tag:", error);
        setStatus(`Could not add tag: ${error.message}`, "error");
    } finally {
        if (createTagButton) createTagButton.disabled = false;
        if (addTagButton) {
            addTagButton.disabled = isNewNote || selectedNoteId === null;
        }
    }
}

async function removeCurrentTag(tagId) {
    if (selectedNoteId === null || isNewNote) return;

    const noteId = selectedNoteId;

    try {
        await removeTagFromNote(noteId, tagId);

        const note = notes.find(item => item.id === noteId);
        if (note) {
            note.tags = (note.tags ?? []).filter(tag => String(tag.id) !== String(tagId));
        }

        if (selectedNoteId !== noteId || isNewNote) {
            renderNotes();
            return;
        }

        selectedTags = selectedTags.filter(
            tag => String(tag.id) !== String(tagId)
        );

        renderTags();
        renderAvailableTags();
        renderNotes();
        setStatus("Tag removed", "saved");

    } catch (error) {
        console.error("Failed to remove tag:", error);
        setStatus(`Could not remove tag: ${error.message}`, "error");
    }
}


// --------------------------------------------------
// DELETE NOTE
// --------------------------------------------------

async function deleteCurrentNote() {
    if (isNewNote || selectedNoteId === null) return;

    const noteId = selectedNoteId;
    const confirmed = window.confirm("Are you sure you want to delete this note?");
    if (!confirmed) return;

    if (deleteButton) deleteButton.disabled = true;

    try {
        await deleteNote(noteId);

        notes = notes.filter(note => note.id !== noteId);

        if (selectedNoteId === noteId) {
            selectedNoteId = null;
            isNewNote = false;
            isDirty = false;
            selectedTags = [];
            setTagPopoverOpen(false);
        }

        updateTagCatalog();
        render();
        setStatus("Note deleted", "saved");

    } catch (error) {
        console.error("Failed to delete note:", error);
        setStatus(`Delete failed: ${error.message}`, "error");
    } finally {
        if (deleteButton) deleteButton.disabled = false;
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
addTagButton?.addEventListener("click", toggleTagPopover);
createTagButton?.addEventListener("click", () => addCurrentTag());
deleteButton?.addEventListener("click", deleteCurrentNote);
searchInput?.addEventListener("input", renderNotes);
sortBySelect?.addEventListener("change", () => {
    sortBy = sortBySelect.value;
    renderNotes();
});
sortOrderButton?.addEventListener("click", () => {
    sortOrder = sortOrder === "desc" ? "asc" : "desc";
    const label = sortOrder === "desc" ? "Newest first" : "Oldest first";
    sortOrderButton.textContent = sortOrder === "desc" ? "↓" : "↑";
    sortOrderButton.title = label;
    sortOrderButton.setAttribute("aria-label", label);
    renderNotes();
});
titleInput?.addEventListener("input", markDirty);
contentInput?.addEventListener("input", markDirty);

tagInput?.addEventListener("keydown", event => {
    if (event.key === "Enter") {
        event.preventDefault();
        addCurrentTag();
    }
});

// Close the tag picker when the user clicks elsewhere.
document.addEventListener("pointerdown", event => {
    if (!isTagPopoverOpen) return;

    const target = event.target;
    if (
        target instanceof Node &&
        !tagPopover?.contains(target) &&
        !addTagButton?.contains(target)
    ) {
        setTagPopoverOpen(false);
    }
});

// Escape first closes the tag picker. A subsequent Escape deselects the note.
window.addEventListener("keydown", event => {
    if (event.defaultPrevented || event.isComposing) return;

    const target = event.target;
    const isTyping = target instanceof HTMLElement && (
        target.isContentEditable ||
        target.matches("input, textarea, select")
    );

    if (event.key === "Escape") {
        if (isTagPopoverOpen) {
            event.preventDefault();
            setTagPopoverOpen(false, { returnFocus: true });
        } else if (selectedNoteId !== null || isNewNote) {
            event.preventDefault();
            deselectNote();
        }
        return;
    }

    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
        event.preventDefault();
        if (isNewNote || selectedNoteId !== null) saveCurrentNote();
        return;
    }

    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "n") {
        event.preventDefault();
        startNewNote();
        return;
    }

    if (event.key === "Delete" && !isTyping && !event.ctrlKey && !event.metaKey && !event.altKey) {
        const focusedFilter = target instanceof Element
            ? target.closest(".tag-filter-chip")
            : null;
        if (focusedFilter) {
            const tag = allTags.find(item => String(item.id) === focusedFilter.dataset.tagId);
            if (tag) deleteTagGlobally(tag);
        } else if (target instanceof Element && target.closest(".tag-filter-item")) {
            // Focus is inside tag controls; never fall through to deleting a note.
            return;
        } else if (selectedNoteId !== null && !isNewNote) {
            deleteCurrentNote();
        }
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
    // The initial selection is deliberately empty; notes are only opened
    // after an explicit click in the sidebar.
    render();
    loadNotes();
}
