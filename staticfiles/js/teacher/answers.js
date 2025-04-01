const q_ref = [];
let current_q = -1;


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

        document.getElementById("next_btn").addEventListener( 'click', function () {
            load_question(current_q + 1);
        })


})



function exam_init(){
    fetch( window.location.href + "?source=ajax").then(response => response.json()).then(data => {
        console.log(data['q_list']);
        const side_q_nav = document.getElementById('side_q_nav');
        for (let i = 0; i < data['q_list'].length; i++) {
            q_ref.push(data['q_list'][i][0]);
            side_q_nav.insertAdjacentHTML('beforeend', `
                <button type="button" data-q_ref='${i}' id='q_btn_${i}' class="side_nav_q_btn btn btn-${data['q_list'][i][1]} m-2 position-relative">
                  ${i + 1}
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


            document.getElementById('question_title').innerText = `Exam Instructions`;
            document.getElementById('question_content').innerText = data['exam_instruction'];
            document.getElementById('question_answer').innerHTML = '';
        })
        return false;
    }
    else if (q_ref_index >= q_ref.length){
        return false;
    }
    fetch(window.location.href+`/${q_ref[q_ref_index]}`).then(response => response.json()).then(data => {
        if (data['error']){
            console.log(data['error']);
            return false;
        }


        current_q = q_ref_index;


        document.getElementById('question_title').innerText = `Q.${q_ref_index + 1} (${data['score']}/${data['weight']} Marks)`;
        document.getElementById('question_content').innerText = data['question_content'];
        document.getElementById('question_answer').innerHTML = `<div id='form_error' class='text-danger'></div> <form id='answer_form' data-q_type="${data['type']}"></form>`;
        const answer_form = document.getElementById('answer_form');
        if (data['type'] === 'multiple choice'){
            data['options'].forEach((option) => {
                answer_form.insertAdjacentHTML('beforeend', `
                <div class="mb-3">
                  <input type="radio" class="btn-check" value="${option[0]}" id="opt${option[0]}" autocomplete="off" disabled>
                  <label class="btn btn-${option[3]? 'success': (option[2]? 'danger':'outline-primary')}" for="opt${option[0]}">${option[1]}</label>
                </div>
            `);
            })
        }
        else{
            if (data['essay_answer']){
                answer_form.insertAdjacentHTML('beforeend', `
                <div class="mb-3 ">
                  <label for="essay_answer">Answer:</label>
                  <textarea disabled class="form-control ${data['score'] === data['weight'] ? 'text-bg-success' : (data['score'] === 0.0 ? 'text-bg-danger': 'text-bg-warning')}" id="essay_answer" rows="3">${data['essay_answer']}</textarea>
                </div>
            `);
            }
            if (data['ideal_answer']){
                answer_form.insertAdjacentHTML('beforeend', `
                <div class="mb-3">
                  <label for="ideal_answer">Ideal Answer:</label>
                  <textarea disabled class="form-control" id="ideal_answer" rows="3">${data['ideal_answer']}</textarea>
                </div>
            `);
            }
            if (data['essay_remarks']){
                answer_form.insertAdjacentHTML('beforeend', `
                <div class="mb-3">
                  <label for="essay_remarks">Essay Remarks:</label>
                  <textarea disabled class="form-control" id="essay_remarks" rows="3">${data['essay_remarks']}</textarea>
                </div>
            `);
            }

        }

    })
}



function sideToggle(){
            const exam_sidebar = document.getElementById("exam_sidebar");
            exam_sidebar.classList.toggle("side-toggle");
            document.getElementById("main").classList.toggle("main-toggle");
            if (exam_sidebar.classList.contains('side-toggle')){
                document.getElementById("openbtn").innerHTML = `<i class="fa-solid  fa-chevron-left"></i>`;
            }
            else {
                document.getElementById("openbtn").innerHTML = `<i class="fa-solid  fa-chevron-right"></i>`;
            }

        }
