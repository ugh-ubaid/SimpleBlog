from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "your_secret_key"

# MySQL configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'password'
app.config['MYSQL_DB'] = 'blog_db'

mysql = MySQL(app)

# Home page
@app.route('/')
def index():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM posts ORDER BY created_at DESC")
    posts = cur.fetchall()
    cur.close()
    return render_template('index.html', posts=posts)

# View single post
@app.route('/post/<int:id>', methods=['GET','POST'])
def post(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM posts WHERE id=%s", (id,))
    post = cur.fetchone()

    cur.execute("SELECT * FROM comments WHERE post_id=%s ORDER BY created_at ASC", (id,))
    comments = cur.fetchall()

    if request.method == 'POST':
        if 'user' not in session:
            flash('Login to comment.')
            return redirect(url_for('login'))
        comment_text = request.form['comment']
        cur.execute("INSERT INTO comments(post_id, username, comment) VALUES(%s,%s,%s)",
                    (id, session['user'], comment_text))
        mysql.connection.commit()
        flash('Comment added!')
        return redirect(url_for('post', id=id))

    cur.close()
    return render_template('post.html', post=post, comments=comments)

# Create post
@app.route('/create', methods=['GET','POST'])
def create_post():
    if 'user' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO posts(title, content, author) VALUES(%s,%s,%s)",
                    (title, content, session['user']))
        mysql.connection.commit()
        cur.close()
        flash('Post created!')
        return redirect(url_for('index'))

    return render_template('create_post.html')

# Edit post
@app.route('/edit/<int:id>', methods=['GET','POST'])
def edit_post(id):
    if 'user' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM posts WHERE id=%s", (id,))
    post = cur.fetchone()

    if post[3] != session['user']:
        flash('You cannot edit this post!')
        return redirect(url_for('index'))

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        cur.execute("UPDATE posts SET title=%s, content=%s WHERE id=%s",
                    (title, content, id))
        mysql.connection.commit()
        cur.close()
        flash('Post updated!')
        return redirect(url_for('post', id=id))

    cur.close()
    return render_template('edit_post.html', post=post)

# Delete post
@app.route('/delete/<int:id>')
def delete_post(id):
    if 'user' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM posts WHERE id=%s", (id,))
    post = cur.fetchone()
    if post[3] != session['user']:
        flash('You cannot delete this post!')
        return redirect(url_for('index'))

    cur.execute("DELETE FROM posts WHERE id=%s", (id,))
    cur.execute("DELETE FROM comments WHERE post_id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    flash('Post deleted!')
    return redirect(url_for('index'))

# Register
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = generate_password_hash(request.form['password'])
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users(username,password) VALUES(%s,%s)", (username, password))
        mysql.connection.commit()
        cur.close()
        flash('Registration successful! Login now.')
        return redirect(url_for('login'))
    return render_template('register.html')

# Login
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[2], password):
            session['user'] = user[1]
            flash('Logged in successfully!')
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials')
            return redirect(url_for('login'))

    return render_template('login.html')

# Logout
@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Logged out successfully!')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
