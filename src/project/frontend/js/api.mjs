const API_BASE_URL = "/api/v1";


async function request(endpoint, options = {}) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        },
        ...options
    });

    if (!response.ok) {
        let message = `HTTP ${response.status}`;

        try {
            const error = await response.json();
            message = error.detail || message;
        } catch {}

        throw new Error(message);
    }

    if (response.status === 204) {
        return null;
    }

    return response.json();
}


export async function getNotes({ includeTags = false, sortBy = "updated_at", order = "desc" } = {}) {
    const params = new URLSearchParams({ sort_by: sortBy, order });
    if (includeTags) params.set("include_tags", "true");
    return request(`/notes?${params.toString()}`);
}


export async function getNote(noteId) {
    return request(`/notes/${noteId}`);
}


export async function createNote(note) {
    return request("/notes", {
        method: "POST",
        body: JSON.stringify(note)
    });
}


export async function updateNote(noteId, note) {
    return request(`/notes/${noteId}`, {
        method: "PUT",
        body: JSON.stringify(note)
    });
}


export async function deleteNote(noteId) {
    return request(`/notes/${noteId}`, {
        method: "DELETE"
    });
}


export async function getTags() {
    return request("/tags");
}


export async function getNoteTags(noteId) {
    return request(`/notes/${noteId}/tags`);
}


export async function addTagToNote(noteId, name) {
    return request(`/notes/${noteId}/tags`, {
        method: "POST",
        body: JSON.stringify({ name })
    });
}


export async function removeTagFromNote(noteId, tagId) {
    return request(`/notes/${noteId}/tags/${tagId}`, {
        method: "DELETE"
    });
}


export async function deleteTag(tagId) {
    return request(`/tags/${tagId}`, { method: "DELETE" });
}
