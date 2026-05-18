from flask import Blueprint

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')

from api.cuisines import *
from api.dishes import *
from api.search import *
from api.auth import *
from api.user import *
from api.ai import *
