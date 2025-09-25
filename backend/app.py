from flask import Flask, request, jsonify
from flask_cors import CORS
from models import db, Issue
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///issues.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Enable CORS for all routes
CORS(app)

# Initialize database
db.init_app(app)

def create_tables():
    with app.app_context():
        db.create_all()

        # Add sample data if no issues exist
        if Issue.query.count() == 0:
            sample_issues = [
                Issue(title="Fix login bug", description="Users cannot log in with special characters", 
                      status="Open", priority="High", assignee="John Doe"),
                Issue(title="Implement dark mode", description="Add dark theme support", 
                      status="In Progress", priority="Medium", assignee="Jane Smith"),
                Issue(title="Database optimization", description="Optimize slow queries", 
                      status="Closed", priority="Critical", assignee="Bob Johnson"),
                Issue(title="Add user notifications", description="Implement push notifications", 
                      status="Open", priority="Low", assignee="Alice Brown"),
                Issue(title="Update documentation", description="Update API documentation", 
                      status="In Progress", priority="Medium", assignee="Mike Wilson")
            ]
            db.session.add_all(sample_issues)
            db.session.commit()

# --------------------
# Routes
# --------------------

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok"})

@app.route('/issues', methods=['GET'])
def get_issues():
    # Get query parameters
    search = request.args.get('search', '')
    status_filter = request.args.get('status', '')
    priority_filter = request.args.get('priority', '')
    assignee_filter = request.args.get('assignee', '')
    sort_by = request.args.get('sortBy', 'updatedAt')
    sort_order = request.args.get('sortOrder', 'desc')
    page = int(request.args.get('page', 1))
    page_size = int(request.args.get('pageSize', 10))
    
    # Build query
    query = Issue.query
    
    if search:
        query = query.filter(Issue.title.contains(search))
    if status_filter:
        query = query.filter(Issue.status == status_filter)
    if priority_filter:
        query = query.filter(Issue.priority == priority_filter)
    if assignee_filter:
        query = query.filter(Issue.assignee.contains(assignee_filter))
    
    # Sorting
    if hasattr(Issue, sort_by):
        column = getattr(Issue, sort_by)
        query = query.order_by(column.desc() if sort_order == 'desc' else column.asc())
    
    total = query.count()
    issues = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return jsonify({
        'issues': [issue.to_dict() for issue in issues],
        'total': total,
        'page': page,
        'pageSize': page_size,
        'totalPages': (total + page_size - 1) // page_size
    })

@app.route('/issues/<int:issue_id>', methods=['GET'])
def get_issue(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    return jsonify(issue.to_dict())

@app.route('/issues', methods=['POST'])
def create_issue():
    data = request.get_json()
    if not data or 'title' not in data:
        return jsonify({'error': 'Title is required'}), 400
    
    issue = Issue(
        title=data['title'],
        description=data.get('description', ''),
        status=data.get('status', 'Open'),
        priority=data.get('priority', 'Medium'),
        assignee=data.get('assignee', '')
    )
    db.session.add(issue)
    db.session.commit()
    return jsonify(issue.to_dict()), 201

@app.route('/issues/<int:issue_id>', methods=['PUT'])
def update_issue(issue_id):
    issue = Issue.query.get_or_404(issue_id)
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    if 'title' in data: issue.title = data['title']
    if 'description' in data: issue.description = data['description']
    if 'status' in data: issue.status = data['status']
    if 'priority' in data: issue.priority = data['priority']
    if 'assignee' in data: issue.assignee = data['assignee']
    issue.updated_at = datetime.utcnow()
    
    db.session.commit()
    return jsonify(issue.to_dict())

if __name__ == '__main__':
    create_tables()  # ✅ initialize DB before running app
    app.run(debug=True, host='0.0.0.0', port=5000)
