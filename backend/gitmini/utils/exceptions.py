class GitminiError(Exception):
    """A recoverable error suitable for CLI and API users."""


class RepositoryNotFound(GitminiError): pass
class RepositoryAlreadyExists(GitminiError): pass
class InvalidObject(GitminiError): pass
class ObjectNotFound(GitminiError): pass
class InvalidReference(GitminiError): pass
class DirtyWorkingDirectory(GitminiError): pass
class InvalidPath(GitminiError): pass
class NothingToCommit(GitminiError): pass
class RepositoryBusy(GitminiError): pass
class MergeConflict(GitminiError): pass
