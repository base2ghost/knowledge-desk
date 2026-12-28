import { describe, test } from "node:test";
import assert from "node:assert/strict";

import {
    createNote,
    updateNote,
    deleteNote,
    searchNotes,
} from "../js/notes.mjs";


const initialNotes = [
    {
        id: 1,
        title: "Python",
        content: "Learning Python",
    },
    {
        id: 2,
        title: "JavaScript",
        content: "Learning JavaScript",
    },
];


describe("Knowledge Desk — Notes", () => {

    test("Create a note", () => {

        const result = createNote(initialNotes, "New note", "Content");

        assert.equal(result.length, 3);

        assert.deepEqual(result[2], {
            id: 3,
            title: "New note",
            content: "Content",
        });

    });


    test("Update a note", () => {

        const result = updateNote(
            initialNotes,
            1,
            { title: "Updated Python" }
        );

        assert.equal(result[0].title, "Updated Python");

    });


    test("Delete a note", () => {

        const result = deleteNote(initialNotes, 1);

        assert.equal(result.length, 1);
        assert.equal(result[0].id, 2);

    });


    test("Search by title", () => {

        const result = searchNotes(initialNotes, "python");

        assert.equal(result.length, 1);
        assert.equal(result[0].id, 1);

    });


    test("Search by content", () => {

        const result = searchNotes(initialNotes, "learning javascript");

        assert.equal(result.length, 1);
        assert.equal(result[0].id, 2);

    });


    test("Search with no matches", () => {

        const result = searchNotes(initialNotes, "unknown");

        assert.deepEqual(result, []);

    });


    test("Original notes remain unchanged", () => {

        createNote(initialNotes, "Another note");

        assert.equal(initialNotes.length, 2);

    });

});