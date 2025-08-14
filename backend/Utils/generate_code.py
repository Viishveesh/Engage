import boto3
from boto3.dynamodb.conditions import Attr

# Initialize the table
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')  # Update region if needed
courses_table = dynamodb.Table('CoursesTable')

def generate_course_code(title, intake, year):
    # Step 1: Create acronym from first 3 words of title
    words = title.split()
    acronym = ''.join(word[0].upper() for word in words[:3])

    # Step 2: Create prefix
    prefix = f"{acronym}-{intake.upper()}-{year}"

    # Step 3: Scan for existing course codes starting with this prefix
    response = courses_table.scan(
        FilterExpression=Attr("code").begins_with(prefix)
    )
    existing_count = len(response.get("Items", []))

    # Step 4: Generate final code with incremented suffix
    counter = f"{existing_count + 1:03d}"  # e.g., 001, 002, ...
    return f"{prefix}-{counter}"
