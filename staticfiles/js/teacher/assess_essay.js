const q_ref = [];
let current_q = -1;
const csrf_token = getCookie('csrftoken');

window.addEventListener('DOMContentLoaded', () => {
    exam_init();
    if (window.innerWidth > 540){
        sideToggle();
    }

    document.body.addEventListener( 'click', function ( event ) {
        if( event.target.classList.contains('side_nav_q_btn') ) {
            load_question(parseInt(event.target.dataset.q_ref));
            if (window.innerWidth <= 540){
                sideToggle();
            }
          }
    })
        document.getElementById("previous_btn").addEventListener( 'click', function () {
            load_question(current_q - 1);

        })
        document.getElementById("skip_btn").addEventListener( 'click', function () {
            load_question(current_q + 1);
        })
        document.getElementById("next_btn").addEventListener( 'click', function () {
            submit_assessment();
        })


})



function exam_init(){
    fetch( window.location.href + "?source=ajax").then(response => response.json()).then(data => {
        const side_q_nav = document.getElementById('side_q_nav');
        for (let i = 0; i < data['q_list'].length; i++) {
            q_ref.push(data['q_list'][i][0]);
            side_q_nav.insertAdjacentHTML('beforeend', `
                <button type="button" data-q_ref='${i}' id='q_btn_${i}' class="side_nav_q_btn btn btn-${data['q_list'][i][1] ? 'primary' : 'secondary' } m-2 position-relative">
                  ${data['q_list'][i][0]}
                  
                </button>
            `);

        }
    })
}

function load_question(q_ref_index){
     if (q_ref_index < 0){
        fetch(window.location.href+`/0`).then(response => response.json()).then(data => {
            if (data['error']) {
                console.log(data['error']);
                return false;
            }


            current_q = -1;


            document.getElementById('question_title').innerText = `Essay question ${data['q_weight']} Marks`;
            document.getElementById('question_content').innerText = data['q_content'];
            document.getElementById('question_answer').innerHTML = '';
            document.getElementById('student_info').innerText = '';

        })
        return false;
    }
    else if (q_ref_index >= q_ref.length){
        console.log('submit page here');
        current_q = q_ref.length;

        document.getElementById('student_info').innerText = '';
        document.getElementById('question_title').innerText = `That was the last one!`;
        document.getElementById('question_content').innerText = '';
        document.getElementById('question_answer').innerHTML = `
            <a href="${exit_url}" class="btn btn-link">Go to Essay list</a>
            `;
        return false;
    }
    fetch(window.location.href+`/${q_ref[q_ref_index]}`).then(response => response.json()).then(data => {
        if (data['error']){
            console.log(data['error']);
            return false;
        }


        current_q = q_ref_index;

        document.getElementById('student_info').innerText = data['student_info'];
        document.getElementById('question_title').innerText = `Weight: (${data['weight']} Marks)`;
        document.getElementById('question_content').innerText = data['question_content'];
        document.getElementById('question_answer').innerHTML = ` <form id='answer_form' ></form>`;
        const answer_form = document.getElementById('answer_form');
        answer_form.insertAdjacentHTML('beforeend', `
                <div class="input-group ps-0 mb-2">
                    <label class="input-group-text" for="essay_answer">Answer:</label>
                    <textarea name="q-answer" disabled   class="form-control" id="essay_answer" >${data['essay_answer']}</textarea>
                </div>
                <div id='form_error' class='text-danger'></div>
                <div class="input-group ps-0 mb-2">
                    <label class="input-group-text" for="essay_score">Score:</label>
                    <input type="number" required name="q-score"  value="${data['essay_score'] ? data['essay_score'] : ''}" step="any" min="0" max="${data['weight']}" class="form-control" placeholder="score" id="essay_score">
                    <span class="input-group-text">Marks</span>
                </div>
                <div class="input-group ps-0 mb-2">
                    <label class="input-group-text text-wrap" for="essay_remarks">Remarks:</label>
                    <textarea name="q-remarks" placeholder="(optional) Your remarks for the answer given" class="form-control" id="essay_remarks" rows="3">${data['essay_remarks'] ? data['essay_remarks'] : ''}</textarea>
                </div>
               
                
            `);

    })
}


function submit_assessment(){
    if (!((current_q >= 0) && (current_q < q_ref.length ))){
        load_question(current_q + 1);
        return false;
    }
    if (!validate_form()){
        return false;
    }
     fetch(window.location.href+`/${q_ref[current_q]}`, {
         method: 'POST',
         headers: {'X-CSRFToken': csrf_token},
         mode: 'same-origin',
         body: JSON.stringify({
                  essay_remarks: document.getElementById('essay_remarks').value,
                  essay_score: document.getElementById('essay_score').value
                })
     }).then(response => response.json()).then(data => {
            if (data['error']){
                document.getElementById('form_error').innerText = data['error'];
                return false;
            }
            const side_nav_btn = document.getElementById(`q_btn_${current_q}`);
             if (side_nav_btn.classList.contains('btn-secondary')){
                 side_nav_btn.classList.remove('btn-secondary');
                 side_nav_btn.classList.add('btn-primary');
             }
            load_question(current_q + 1);
     })
}


function validate_form(){
    const essay_score = document.getElementById('essay_score');
    const essay_remarks = document.getElementById('essay_remarks');
        if (!essay_score.checkValidity()) {
            document.getElementById('form_error').innerHTML = essay_score.validationMessage;
            return false;
        }
        if (!essay_remarks.checkValidity()) {
            document.getElementById('form_error').innerHTML = essay_remarks.validationMessage;
            return false;
        }
    return true;
}

function sideToggle(){
            const exam_sidebar = document.getElementById("exam_sidebar");
            exam_sidebar.classList.toggle("side-toggle");
            document.getElementById("main").classList.toggle("main-toggle");
            if (exam_sidebar.classList.contains('side-toggle')){
                document.getElementById("openbtn").innerText = '<';
            }
            else {
                document.getElementById("openbtn").innerText = '>';
            }

        }
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}