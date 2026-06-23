import json
from contextlib import asynccontextmanager
from typing import List, Optional, Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response

from schemas.book import BookIn, BookOut


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        with open("db/books.json") as file:
            books = json.load(file)
            app.state.books = books
    except FileNotFoundError:
        app.state.books = []

    yield

    with open("db/books.json", "w") as file:
        json.dump(app.state.books, file, indent=4)

    del app.state.books


app = FastAPI(title="Library API", lifespan=lifespan)


@app.get("/books", response_model=List[BookOut])
def get_books(
    limit: Annotated[int, Query(le=50)] = 10,
    author: Annotated[Optional[str], Query()] = None,
    min_year: Annotated[Optional[int], Query(ge=1000)] = None,
    max_year: Annotated[Optional[int], Query(le=2026)] = None,
):
    filtered_books = app.state.books.copy()
    if author:
        filtered_books = [
            b for b in filtered_books if author.lower() in b["author"].lower()
        ]
    if min_year:
        filtered_books = [b for b in filtered_books if b["year"] >= min_year]
    if max_year:
        filtered_books = [b for b in filtered_books if b["year"] <= max_year]

    filtered_books = filtered_books[:limit]

    return filtered_books


@app.get("/books/{book_id}", response_model=BookOut)
def get_book(book_id: int):
    for book in app.state.books:
        if book["id"] == book_id:
            return book

    raise HTTPException(status_code=404, detail="Requested book was not found.")


@app.post("/books", status_code=201, response_model=BookOut)
def insert_book(book: BookIn):
    new_book_id = max((b["id"] for b in app.state.books), default=0) + 1
    new_book = {"id": new_book_id, **book.model_dump()}
    app.state.books.append(new_book)
    return new_book


@app.delete("/books/{book_id}", status_code=204)
def delete_book(book_id: int):
    for index, book in enumerate(app.state.books):
        if book["id"] == book_id:
            del app.state.books[index]
            return Response(status_code=204)

    raise HTTPException(status_code=404, detail="Book was not found.")
