from flask import Flask, render_template, request, redirect, session
import mysql.connector, os

app = Flask(__name__)
app.secret_key = 'secret123'

UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",   # default in XAMPP
        database="recipe_db"
    )
# DB INIT


# HOME + SEARCH
@app.route('/')
def index():
    search = request.args.get('search')

    conn = get_db_connection()
    cur = conn.cursor()

    if search:
        cur.execute("SELECT * FROM Recipe WHERE title LIKE %s", ('%'+search+'%',))
    else:
        cur.execute("SELECT * FROM Recipe")

    recipes = cur.fetchall()

    avg_ratings = {}
    for r in recipes:
       cur.execute("SELECT AVG(rating) FROM Review WHERE recipe_id=%s", (r[0],))
       avg = cur.fetchone()[0]
       avg_ratings[r[0]] = round(avg,1) if avg else None

    reviews_data = {}
    for r in recipes:
       cur.execute("SELECT rating, comment FROM Review WHERE recipe_id=%s", (r[0],))
       reviews_data[r[0]] = cur.fetchall()
    conn.close()
    return render_template(
    'index.html',
    recipes=recipes,
    avg_ratings=avg_ratings,
    reviews_data=reviews_data
    )

# REGISTER
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO User(username,password) VALUES (%s,%s)",
                    (request.form['username'], request.form['password']))
        conn.commit()
        conn.close()
        return redirect('/login')
    return render_template('register.html')

# LOGIN
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM User WHERE username=%s AND password=%s",
                    (request.form['username'], request.form['password']))
        user = cur.fetchone()
        conn.close()

        if user:
            session['user_id'] = user[0]
            session['username'] = user[1]
            return redirect('/')
    return render_template('login.html')

# LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# ADD
@app.route('/add', methods=['GET','POST'])
def add():
    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':
        file = request.files['image']
        filename = file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO Recipe(user_id,title,description,cuisine,image) VALUES (%s,%s,%s,%s,%s)",
                    (session['user_id'], request.form['title'],
                     request.form['description'], request.form['cuisine'], filename))
        conn.commit()
        conn.close()
        return redirect('/')

    return render_template('add_recipe.html')

# LIKE
@app.route('/like/<int:id>')
def like(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE Recipe SET likes = likes + 1 WHERE recipe_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect('/')

# DELETE
@app.route('/delete/<int:id>')
def delete(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM Recipe WHERE recipe_id=%s", (id,))
    conn.commit()
    conn.close()
    return redirect('/')

# UPDATE
@app.route('/update/<int:id>', methods=['GET','POST'])
def update(id):
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        cur.execute("UPDATE Recipe SET title=%s,description=%s,cuisine=%s WHERE recipe_id=%s",
                    (request.form['title'], request.form['description'],
                     request.form['cuisine'], id))
        conn.commit()
        conn.close()
        return redirect('/')

    cur.execute("SELECT * FROM Recipe WHERE recipe_id=%s", (id,))
    recipe = cur.fetchone()
    conn.close()
    return render_template('update_recipe.html', recipe=recipe)

# REVIEW
@app.route('/review/<int:id>', methods=['POST'])
def review(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO Review(recipe_id,rating,comment) VALUES (%s,%s,%s)",
                (id, request.form['rating'], request.form['comment']))
    conn.commit()
    conn.close()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True)