from flask import Flask, render_template, request, redirect, url_for, session
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
import config  # config.py should contain MYSQL_HOST, MYSQL_USER, etc.

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# Database Configuration
app.config['MYSQL_HOST'] = config.MYSQL_HOST
app.config['MYSQL_USER'] = config.MYSQL_USER
app.config['MYSQL_PASSWORD'] = config.MYSQL_PASSWORD
app.config['MYSQL_DB'] = config.MYSQL_DB

mysql = MySQL(app)

# ---------------- Routes ---------------- #

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM addresses WHERE user_id = %s", (session['user_id'],))
    addresses = cur.fetchall()
    cur.close()

    return render_template('dashboard.html', username=session['user_name'], addresses=addresses)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
                    (name, email, hashed_password))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user[3], password):
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/add_address', methods=['GET', 'POST'])
def add_address():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM users WHERE id = %s", (user_id,))
    user = cur.fetchone()
    print("📌 Fetched user:", user)
    
    if not user:
        cur.close()
        return "❌ Error: User not found in database", 400

    if request.method == 'POST':
        name = request.form['name']
        street = request.form['street']
        city = request.form['city']
        state = request.form['state']
        pincode = request.form['pincode']

        try:
            cur.execute("""
                INSERT INTO addresses (user_id, name, street, city, state, pincode)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (user_id, name, street, city, state, pincode))
            mysql.connection.commit()
            print("✅ Address added successfully.")
            return redirect(url_for('index'))
        except Exception as e:
            print("❌ Error inserting address:", e)
            return f"Database Error: {e}", 500
        finally:
            cur.close()
    return render_template('add_address.html')

@app.route('/edit_address/<int:id>', methods=['GET', 'POST'])
def edit_address(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    if request.method == 'POST':
        name = request.form['name']
        street = request.form['street']
        city = request.form['city']
        state = request.form['state']
        pincode = request.form['pincode']

        cur.execute("""
            UPDATE addresses SET name = %s, street = %s, city = %s, state = %s, pincode = %s
            WHERE id = %s AND user_id = %s
        """, (name, street, city, state, pincode, id, session['user_id']))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('index'))
    else:
        cur.execute("SELECT * FROM addresses WHERE id = %s AND user_id = %s", (id, session['user_id']))
        address = cur.fetchone()
        cur.close()
        if not address:
            return "Unauthorized", 403
        return render_template('edit_address.html', address=address)

@app.route('/delete_address/<int:id>')
def delete_address(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM addresses WHERE id = %s AND user_id = %s", (id, session['user_id']))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('index'))

# ------------- Run the App -------------- #
if __name__ == '__main__':
    app.run(debug=True)
