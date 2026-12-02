from typing import Any, Literal

from pydantic import BaseModel, Field


class Paths(BaseModel):
    paths: list[str] = Field(min_length=1, max_length=1000)


class Named(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class CommitRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    author: str = Field(default="Local user", min_length=1, max_length=200)


class Resolution(BaseModel):
    path: str
    choice: Literal["ours", "theirs", "manual", "delete"]
    content: str | None = Field(default=None, max_length=500000)


class PathRequest(BaseModel):
    path: str


class InitRequest(BaseModel):
    default_branch: str = "main"


class Change(BaseModel):
    path: str
    status: str


class Status(BaseModel):
    branch: str | None
    head: str | None
    staged: list[Change]
    unstaged: list[Change]
    untracked: list[str]
    conflicts: list[str]
    merging: bool
    merge_source: str | None = None


class Result(BaseModel):
    result: Any


class RepositoryInfo(BaseModel):
    id: str
    name: str
    path: str
    initialized: bool
