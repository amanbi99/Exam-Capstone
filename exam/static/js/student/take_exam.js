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
            submit_answer();
        })
        document.getElementById("flag_btn").addEventListener( 'click', function () {
            flag_current_question();
        })

})



function exam_init(){
    fetch( window.location.href).then(response => response.json()).then(data => {
        const side_q_nav = document.getElementById('side_q_nav');
        for (let i = 0; i < data['q_list'].length; i++) {
            q_ref.push(data['q_list'][i][0]);
            side_q_nav.insertAdjacentHTML('beforeend', `
                <button type="button" data-q_ref='${i}' id='q_btn_${i}' class="side_nav_q_btn btn btn-primary m-2 position-relative">
                  ${i + 1}
                  ${data['q_list'][i][1] ? " <span class='position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger'>\n" +
                "                    <i class='fa-solid fa-flag'></i>\n" +
                "                  </span> " : "" }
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
            if (data['redirect']) {
                location.href=data['redirect'];
                return false;
            }

            current_q = -1;


            document.getElementById('question_title').innerText = `Exam Instructions`;
            document.getElementById('question_content').innerText = data['exam_instruction'];
            document.getElementById('question_answer').innerHTML = '';
        })
        return false;
    }
    else if (q_ref_index >= q_ref.length){
        console.log('submit page here');
        current_q = q_ref.length;
        fetch(window.location.href+`/submit`).then(response => response.json()).then(data => {
            if (data['redirect']) {
                location.href=data['redirect'];
                return false;
            }
            document.getElementById('question_title').innerText = `Well Done!`;
            document.getElementById('question_content').innerText = data['skipped_questions'] ? ` You have skipped ${data['skipped_questions']} questions` : 'You have answered all questions';
            document.getElementById('question_answer').innerHTML = `
                <div id='form_error' >
                   <p class='text-danger'><i class='fa-solid  fa-exclamation-circle'></i> You won't be able to modify/change your answers after submission</p> 
                   <p>click 'Submit Exam' to submit and end your exam</p>  
                </div> 
                <form action="${window.location.href}/submit" method="post" >
                <input type="hidden" name="csrfmiddlewaretoken" value="${csrf_token}">
                <button type="submit" value="submit" class="exam_submit_btn btn btn-primary m-2 position-relative">
                Submit Exam
                </button></form>`;

                

        })
        return false;
    }
    fetch(window.location.href+`/${q_ref[q_ref_index]}`).then(response => response.json()).then(data => {
        if (data['error']){
            console.log(data['error']);
            return false;
        }
        if (data['redirect']) {
            location.href=data['redirect'];
            return false;
        }

        current_q = q_ref_index;


        document.getElementById('question_title').innerText = `Q.${q_ref_index + 1} (${data['weight']} Marks)`;
        document.getElementById('question_content').innerText = data['question_content'];
        document.getElementById('question_answer').innerHTML = `<div id='form_error' class='text-danger'></div> <form id='answer_form' data-q_type="${data['type']}"></form>`;
        const answer_form = document.getElementById('answer_form');
        if (data['type'] === 'multiple choice'){
            data['options'].forEach((option) => {
                answer_form.insertAdjacentHTML('beforeend', `
                <div class="mb-3">
                  <input type="radio" class="btn-check" name="q-answer" value="${option[0]}" id="opt${option[0]}" autocomplete="off" required ${option[2] ? 'checked': ''}>
                  <label class="btn btn-outline-primary" for="opt${option[0]}">${option[1]}</label>
                </div>
            `);
            })
        }
        else{
            answer_form.insertAdjacentHTML('beforeend', `
                <div class="mb-3">
                  
                  <textarea name="q-answer" required ${data['essay_length'] ? "maxlength='"+data['essay_length']+"'": ''} placeholder="Your Answer Here ${data['essay_length'] ? ('In '+data['essay_length']+' characters') : ''}" class="form-control" id="essay_answer" rows="3">${data['essay_answer']}</textarea>
                </div>
            `);
        }

    })
}


function submit_answer(){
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
                  answer: document.getElementById('answer_form').elements["q-answer"].value
                })
     }).then(response => response.json()).then(data => {
            if (data['error']){
                document.getElementById('form_error').innerText = data['error'];
                return false;
            }
            if (data['redirect']) {
                location.href=data['redirect'];
                return false;
            }
            load_question(current_q + 1);
     })
}
function flag_current_question(){
    if (!((current_q >= 0) && (current_q < q_ref.length ))){
        return false;
    }

     fetch(window.location.href+`/${q_ref[current_q]}`, {
         method: 'PATCH',
         headers: {'X-CSRFToken': csrf_token},
         mode: 'same-origin',
     }).then(response => response.json()).then(data => {
            if (data['error']){
                console.log(data['error']);
                return false;
            }

            const nav_btn = document.getElementById('q_btn_'+current_q);
            if (data['flag']){
                nav_btn.insertAdjacentHTML('beforeend', `
                <span class='position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger'>
                    <i class='fa-solid fa-flag'></i>
                </span>
            `);
            }
            else{
                nav_btn.querySelector('span').remove()
            }
     })
}

function validate_form(){
    const form = document.getElementById('answer_form');
    if (form.dataset.q_type === 'multiple choice'){
        if (!form.elements["q-answer"].value){
            document.getElementById('form_error').innerText = 'Please Choose an option to save answer';
            return false;
        }

    }
    else{
        const essay_answer = document.getElementById('essay_answer');
        if (!essay_answer.checkValidity()) {
            document.getElementById('form_error').innerHTML = essay_answer.validationMessage;
            return false;
        }
        if (!essay_answer.value.trim()) {
            document.getElementById('form_error').innerText = 'cant use only spaces for an answer';
            return false;
        }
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