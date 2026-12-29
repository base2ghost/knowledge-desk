import { describe, test } from "node:test";
import assert from "node:assert/strict";

import {
    createNote,
    updateNote,
    deleteNote,
    searchNotes,
    filterNotes,
} from "../js/notes.mjs";


const initialNotes = [
    {
        id: 1,
        title: "Python",
        content: "Learning Python",
        tags: [
            { id: 1, name: "personal" },
            { id: 2, name: "work" },
        ],
    },
    {
        id: 2,
        title: "JavaScript",
        content: "Learning JavaScript",
        tags: [
            { id: 1, name: "personal" },
        ],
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


    test("Include filter matches any selected tag", () => {

        const result = filterNotes(initialNotes, "", ["2"]);

        assert.deepEqual(result.map(note => note.id), [1]);

    });


    test("Multiple included tags use OR matching", () => {

        const result = filterNotes(initialNotes, "", [1, 2]);

        assert.deepEqual(result.map(note => note.id), [1, 2]);

    });


    test("Exclude filter removes notes with an excluded tag", () => {

        const result = filterNotes(initialNotes, "", [], [1]);

        assert.deepEqual(result, []);

    });


    test("Include and exclude filters can be combined", () => {

        const result = filterNotes(initialNotes, "", [1], [2]);

        assert.deepEqual(result.map(note => note.id), [2]);

    });


    test("Text search can be combined with tag filtering", () => {

        const result = filterNotes(initialNotes, "javascript", [1], []);

        assert.deepEqual(result.map(note => note.id), [2]);

    });


    test("Original notes remain unchanged", () => {

        createNote(initialNotes, "Another note");

        assert.equal(initialNotes.length, 2);

    });

});