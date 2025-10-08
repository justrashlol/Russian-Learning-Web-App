from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
from youtube_transcript import fetch_transcript
import re
from translator_deep import translate_text
import json
from stress_and_yo import add_stress_and_yo
from forms import get_word_forms, identify_word_type

app = Flask(__name__)
app.secret_key = "12345"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

app.permanent_session_lifetime = timedelta(minutes=30)

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)

    
    dictionary_words = db.relationship('Dictionary', backref='user', lazy=True)

class Dictionary(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), db.ForeignKey('user.username'), nullable=False)
    russian = db.Column(db.String(150), nullable=False)
    english = db.Column(db.String(150), nullable=False)

    
class YouTubeVideo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    video_url = db.Column(db.String(300), nullable=False)
    example_sentences = db.Column(db.Text, nullable=True)  

@app.route('/')
def create_acc():
    return render_template('create_acc.html')

@app.route('/submit_signup', methods=['POST'])
def submit_signup():
    
    username = request.form['username']
    email = request.form['email']
    password = request.form['password']
    
    
    user_with_username = User.query.filter_by(username=username).first()
    user_with_email = User.query.filter_by(email=email).first()
    
    if user_with_username:
       
        flash("Username already exists! Please choose a different username.", "error")
        return redirect(url_for('create_acc', username=username, email=email))  
    
    if user_with_email:
        
        flash("Email already exists! Please choose a different email.", "error")
        return redirect(url_for('create_acc', username=username, email=email))  
    
    
    hashed_password = generate_password_hash(password)

    
    new_user = User(username=username, email=email, password=hashed_password)
    db.session.add(new_user)
    db.session.commit()

    
    flash("Signup successful! You can now log in.", "success")
    return redirect(url_for('login'))  


@app.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        
        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            
            session.permanent = True
            session['username'] = username

            flash(f"Login Successful! Welcome back, {username}.", "info")
            return redirect(url_for('dashboard', username=username))
        else:
            
            flash("Invalid username or password. Please try again.", "error")
            return redirect(url_for('login'))  
    else:
        if "username" in session:
            flash("You are already logged in!", "info")
            return redirect(url_for('dashboard', username=session['username']))

        return render_template('login.html')


@app.route('/dashboard/<username>', methods=['GET', 'POST'])
def dashboard(username):

    if "username" in session:
        username = session["username"]
        return render_template("dashboard.html", username=username)
    else:
        return redirect(url_for('login'))


@app.route('/logout')
def logout():
    if "username" in session:
        username = session["username"]
        flash(f"You have been logged out, {username}.", "info")
    session.pop("username", None)

    return redirect(url_for('login'))


@app.route('/redirect_me')
def redirect_me():
    val_me = request.args.get('val_me')
    username = session.get('username')
    print(f"Session username: {username}")

    if username is None:
        flash("You need to be logged in to access this page.", "error")
        return redirect(url_for('login'))
    if val_me == 'watchlearn':
        return redirect(url_for('watchlearn', username=username))
    elif val_me == 'addfullno':
        return redirect(url_for('stressyo', username=username))
    elif val_me == 'dictionary':
        return redirect(url_for('dictionary', username=username))
    elif val_me == 'allforms':
        return redirect(url_for('allforms', username=username))


@app.route('/stressyo/<username>', methods=['GET', 'POST'])
def stressyo(username):
    if "username" not in session or session["username"] != username:
        return redirect(url_for('login'))
    if request.method == "POST":
        data = request.get_json()
        fluent_text = data.get("fluent_text", "")
        
        
        if fluent_text:
            
            beginner_text = add_stress_and_yo(fluent_text)
            return jsonify({"beginner_text": beginner_text}), 200
        else:
            return jsonify({"error": "No text provided"}), 400
    
    return render_template("stressyo.html", username=username)




@app.route('/dictionary/<username>', methods=['GET', 'POST'])
def dictionary(username):
    
    if "username" not in session or session["username"] != username:
        flash("You must be logged in to view your dictionary.", "error")
        return redirect(url_for('login'))

    query = request.args.get('q', '').strip()
    
    if query:
        
        words = Dictionary.query.filter(
            Dictionary.username == username,
            (Dictionary.russian.ilike(f"%{query}%")) | (Dictionary.english.ilike(f"%{query}%"))
        ).all()
    else:
        
        words = Dictionary.query.filter_by(username=username).all()

    return render_template("dictionary.html", username=username, words=words, query=query)






@app.route('/edit_word', methods=['POST'])
def edit_word():
    
    data = request.get_json()
    word_id = data.get('id')
    new_translation = data.get('translation')

    if not word_id or not new_translation:
        return jsonify({"success": False, "error": "Missing data"}), 400

    word = Dictionary.query.get(word_id)
    if not word or word.username != session.get('username'):
        return jsonify({"success": False, "error": "Word not found or unauthorized"}), 403

    word.english = new_translation
    db.session.commit()
    return jsonify({"success": True, "message": "Word updated successfully!"})


@app.route('/delete_word', methods=['POST'])
def delete_word():
    data = request.get_json()
    word_id = data.get('id')

    if not word_id:
        return jsonify({"success": False, "error": "Missing word ID"}), 400

    word = Dictionary.query.get(word_id)
    if not word or word.username != session.get('username'):
        return jsonify({"success": False, "error": "Word not found or unauthorized"}), 403

    db.session.delete(word)
    db.session.commit()
    return jsonify({"success": True, "message": "Word deleted successfully!"})


@app.route('/search_words')
def search_words():
    if "username" not in session:
        return jsonify({"error": "Not logged in"}), 401

    username = session["username"]
    query = request.args.get("q", "").strip()

    if query:
        words = Dictionary.query.filter(
            Dictionary.username == username,
            (Dictionary.russian.ilike(f"%{query}%")) | (Dictionary.english.ilike(f"%{query}%"))
        ).all()
    else:
        words = Dictionary.query.filter_by(username=username).all()

    data = [{"id": w.id, "russian": w.russian, "english": w.english} for w in words]
    return jsonify(data)





@app.route('/allforms/<username>', methods=['GET', 'POST'])
def allforms(username):
    if "username" not in session or session["username"] != username:
        flash("You must be logged in to view your dictionary.", "error")
        return redirect(url_for('login'))
    word_to_forms = None
    results = []

    if request.method == 'POST':
        word_to_forms = request.form.get('word1', '').strip()
        if word_to_forms:
            form_case = get_word_forms(word_to_forms)
            results = form_case
        else:
            results = []

    return render_template("allforms.html", results=results, username=username)



@app.route('/watchlearn/<username>', methods=['GET', 'POST'])
def watchlearn(username):
    if "username" not in session or session["username"] != username:
        flash("You must be logged in to view your dictionary.", "error")
        return redirect(url_for('login'))
    return render_template("watchlearn.html", username=username)





@app.route('/get_sentences')
def get_sentences():
    video_url = request.args.get('url')
    
    if not video_url:
        return jsonify({"error": "No URL provided"}), 400
    
    
    video = YouTubeVideo.query.filter_by(video_url=video_url).first()

    if video:
        
        example_sentences = json.loads(video.example_sentences)
        return jsonify({"sentences": example_sentences}), 200  
    else:
        
        russian_text = fetch_transcript(video_url)
        russian_list = re.split(r'(?<=[.!?])\s+', russian_text.strip())  
        english_list = [translate_text(sentence) for sentence in russian_list]  
        
        
        example_sentences = [{"russian": russian, "english": english} for russian, english in zip(russian_list, english_list)]
        
       
        serialized_sentences = json.dumps(example_sentences)
        new_video = YouTubeVideo(video_url=video_url, example_sentences=serialized_sentences)
        db.session.add(new_video)
        db.session.commit()

       
        return jsonify({"sentences": example_sentences}), 201  



@app.route('/add_vocab', methods=['POST'])
def add_vocab():
   
    data = request.get_json()
    vocab = data.get('vocab')
    translation = data.get('translation')
    
    if vocab and translation:
      
        existing_vocab = Dictionary.query.filter_by(username=session['username'], russian=vocab).first()

        if existing_vocab:
       
            return jsonify({"success": False, "error": "This vocabulary already exists in your dictionary."}), 400
        else:
           
            new_vocab = Dictionary(username=session['username'], russian=vocab, english=translation)
            db.session.add(new_vocab)
            db.session.commit()

           
            return jsonify({"success": True, "message": "Vocabulary added successfully!"})
    else:
        return jsonify({"success": False, "error": "Missing vocabulary or translation"}), 400


@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')



if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
