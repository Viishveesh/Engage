from main import app  # your Flask app instance
from mangum import Mangum

handler = Mangum(app)