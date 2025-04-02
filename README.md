### Distinctiveness and Complexity:
#### Distinctiveness
"Exam" is a Django web application designed to facilitate the creation, administration, and participation in online exams, homework, and assignments. Unlike the other projects developed as part of the course, this project focuses on an educational domain, specifically online assessments. While the course projects emphasize content sharing, bidding, communication, or social interaction, "Exam" provides a structured platform for conducting and evaluating academic tests. This shift in purpose and functionality makes it fundamentally distinct. 

One of the key features that sets "Exam" apart is its support for both multiple-choice and essay-style questions. Many online exam systems, including the one used in my college, limit assessments to multiple-choice questions, which can restrict students’ ability to articulate their understanding of a topic. By incorporating essay-style questions, "Exam" allows for more comprehensive evaluations, enabling students to express their thoughts, reasoning, and analytical skills. This flexibility enhances the learning experience, making the system more adaptable for subjects that require written responses rather than just objective answers.

This focus on academic assessment and meaningful student engagement makes "Exam" a unique addition to the projects covered in the course.

#### Complexity
This project uses Django for back end and a moderate amount of javascript for the front end. It includes:
* 10 models with various relationships with one another
* Model properties to make methods accessible from templates
* 2 user roles/ groups (teacher and student) + admin
* 30 url patterns
* ajax calls to work with apis
* Responsive and user-friendly design with theme selection using bootstrap
* Comprehensive admin site
* Supports both multiple-choice and essay-styled questions
* Shuffled questions and choices to minimize cheating during exams
* exam takers can flag questions as a reference
* Flexible exam rules
  - Allow/ deny exam takers to review the exam once it’s over
  - Allow/ deny resume (exam persists on different user sessions)
  - Show score once students finish their exam
* Allows students to self-register or to be registered by teachers based on their batch
* Allows teachers to add/ remove students or batches(from teachers departments) as exam takers
* Prevents concurrent login

### Files created:
* Decorators.py – decorators that are run on top of view functions
* Forms.py – forms and model forms that are used in views
* Utils.py – utility functions that that help avoid code repetitions
* Signals/handlers.py – Django model signals to update question eligibility and assign groups to users
* Static/js/student/take_exam.js – front end javascript for the take exam page. Includes methods to initialize the exam page, load questions, submit answers, flag questions
* Static/js/student/review_exam.js – font end javascript for the review exam page. Includes methods to initialize page, load question and decorate them based on the score
* Static/js/teacher/answers.js – font end javascript for the answers page. Same as review_exam but for teachers
* Static/js/teacher/assess_essay.js – front end javascript for the assess essay page. Includes method to Load essay question and answers and submit score and remarks for the answers.
* Static/js/theme.js – script to switch between themes
* Static/Css/main.css – main stylesheet for pages that include a sidebar
* Static/css/theme.css – stylesheet for the theme switch
* Templates/ - Django template engine syntax infused html files for various views

### How to use App:

-	> pip install -r requirements.txt
-	> python manage.py makemigrations
-	> python manage.py migrate
-	> python manage.py createsuperuser
-	Then using the admin site (/admin) create departments and then add teachers and batches to departments. A teacher can be added to multiple departments. Students can be registered by the admin or can self-register and be registered by teachers based on their batch policy.
-	Users including the admin can use the /login page, and it would redirect them to their home page

### Additional Information:

-	Concurrent logins for a user are not allowed
-	when taking or reviewing exams, shuffled question ids maintained in a javascript array. I chose this as it could be costly to query for all questions, shuffling them then use pagination for every request.
-   time zone is configured to 'Africa/Addis_Ababa'