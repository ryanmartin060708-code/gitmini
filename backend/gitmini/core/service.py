from gitmini.core.engine import Engine
from gitmini.core.checkout import CheckoutOperations
from gitmini.core.diff import DiffOperations
from gitmini.core.merge import MergeOperations
from gitmini.core.graph import GraphOperations


class Gitmini(GraphOperations, MergeOperations, DiffOperations, CheckoutOperations, Engine):
    """Public engine shared by all interfaces."""
