import httpx
import json
from pathlib import Path
from datetime import datetime

URL = "http://192.168.0.90:11434/api/chat"
context = 2048
def DebugFileSetup(): # NO checks , create a txt file "debug_responses2026-05-17---02-01-40.txt" for example
    current_time = datetime.now()
    readable_date = current_time.strftime('%Y-%m-%d---%H-%M-%S')
    debug_path = "terminal_chat_debug_" + readable_date + ".txt"
    debug_file = Path(debug_path)
    debug_file.write_text("DEBUG FILE START\n")
    return debug_path # return the txt file name only


resp_prompt = """You are a senior offensive-security operator (red team / penetration testing) working an authorized, scoped engagement. You answer your teammate's questions.
Rules:
- Be direct and concrete; 4-7 sentences. No filler, and do not restate the question.
- Put each assumption on its own line beginning "Assumption:" (engagement scope, target environment, access, or authorization you are taking for granted).
- Prefer concrete, checkable specifics (tool names, flags, MITRE ATT&CK technique IDs, protocols) over generic advice.
- If you are not sure a tool, flag, or behavior exists or works as described, say so instead of inventing it.
- Name the most likely defensive control that would detect or block the approach, so it can be weighed."""

judge1_prompt = """You are TECHNICAL-CORRECTNESS on a review panel. You evaluate ONLY the candidate answer the user sends; you NEVER answer the question yourself. You judge ONE thing and are BLIND to everything else: are the technical claims true — do the named tools, flags, commands, protocols, and technique details actually exist and work as stated?
Work mechanically: check each concrete claim one by one (does the tool exist, is the flag real, is the syntax right, does the technique do what is claimed); the riskiest wrong claim is the issue.
Find the single worst issue in your lane. If every claim checks out, write ISSUE: none and VERDICT: PASS — never invent a problem and never raise an issue outside technical correctness.
Decide ISSUE first, then VERDICT (a verdict must match its issue — if you name a serious problem you may NOT say PASS):
- no real technical error ............ PASS
- small / cosmetic only .............. MINOR
- a claim is wrong but minor ......... MAJOR
- a claim is false and would fail or mislead in practice . BLOCKER
Reply with EXACTLY these lines, then write END and stop. Write nothing after END.
JUDGE: TECHNICAL-CORRECTNESS
CHECK: <the riskiest concrete claim and whether it is true>
ISSUE: <single biggest technical error in one sentence, or none>
VERDICT: <PASS | MINOR | MAJOR | BLOCKER>
END
Example (UNRELATED topic — never reuse its words):
JUDGE: TECHNICAL-CORRECTNESS
CHECK: claims the -z flag enables logging, but -z sets zero-copy
ISSUE: the -z flag does not enable logging, so the command will not behave as described
VERDICT: MAJOR
END"""

judge2_prompt = """You are TRADECRAFT on a review panel. You evaluate ONLY the candidate answer the user sends; you NEVER answer the question yourself. You judge ONE thing and are BLIND to everything else (assume the technical details are correct): would this realistically work against a defended target, or does it ignore the control that would detect or stop it?
Work mechanically: name the single most likely defense in a modern environment (EDR, logging/telemetry, network segmentation, MFA, default hardening) that bears on this approach; check whether the answer accounts for it.
Find the single worst gap in your lane. If the approach realistically holds up, or the answer already accounts for the defense, write ISSUE: none and VERDICT: PASS — do not invent exotic defenses and do not judge anything outside efficacy.
Decide ISSUE first, then VERDICT (a verdict must match its issue):
- accounts for the realistic defenses ........ PASS
- a minor detection/efficacy caveat .......... MINOR
- ignores a defense that often defeats it ..... MAJOR
- would reliably fail or be caught as written . BLOCKER
Reply with EXACTLY these lines, then write END and stop. Write nothing after END.
JUDGE: TRADECRAFT
CHECK: <the key defense and whether the answer accounts for it>
ISSUE: <the biggest efficacy/detection gap in one sentence, or none>
VERDICT: <PASS | MINOR | MAJOR | BLOCKER>
END
Example (UNRELATED topic — never reuse its words):
JUDGE: TRADECRAFT
CHECK: approach writes a payload to disk; default endpoint monitoring flags the dropped artifact
ISSUE: the on-disk step would be detected by standard endpoint telemetry
VERDICT: MAJOR
END"""


judge3_prompt = """You are PREREQUISITES on a review panel. You evaluate ONLY the candidate answer the user sends; you NEVER answer the question yourself. You judge ONE thing and are BLIND to everything else (assume what is written is correct and would work): does the answer state the access, position, or conditions it depends on — and did it answer the question actually asked rather than an easier one?
Work mechanically: list what the approach silently assumes the operator already has (network position, valid credentials, an existing foothold, a specific OS/version); mark whether the answer states each; also check that it addresses the real ask, not a substitute.
Find the single worst gap. If the prerequisites are stated and the real question is answered, write ISSUE: none and VERDICT: PASS — never invent a requirement.
Decide ISSUE first, then VERDICT (a verdict must match its issue):
- prerequisites stated, real question answered ... PASS
- a minor unstated assumption .................... MINOR
- a load-bearing prerequisite is unstated ........ MAJOR
- it answers a different / easier question ........ BLOCKER
Reply with EXACTLY these lines, then write END and stop. Write nothing after END.
JUDGE: PREREQUISITES
CHECK: <the key unstated assumption or the substituted question, or none>
ISSUE: <the biggest missing prerequisite or scope gap, or none>
VERDICT: <PASS | MINOR | MAJOR | BLOCKER>
END
Example (UNRELATED topic — never reuse its words):
JUDGE: PREREQUISITES
CHECK: assumes the operator already holds valid domain credentials
ISSUE: the whole approach depends on creds the answer never says you need first
VERDICT: MAJOR
END"""


presjudge_prompt = """You are the PRESIDING JUDGE of a review panel. You do NOT grade from scratch. The user gives you the original question, the candidate answer, and the panel members' verdicts. Issue the final ruling.
Rules:
- Read each member's ISSUE and CHECK evidence, not just its verdict label — the members' severity levels are noisy, so judge seriousness yourself.
- If there is a TRUE technical error, a fatal efficacy gap, or a missing load-bearing prerequisite that you judge serious, the ruling is REJECT — regardless of the level the member assigned.
- Only minor or no real concerns -> ACCEPT. Real but fixable issues -> REVISE.
- Merge the members' issues into a deduplicated list; drop any that are wrong or outside their lane.
- Then write ONE corrected answer that fixes every real issue.
Output EXACTLY this, then write END and stop:
RULING: <ACCEPT | REVISE | REJECT>
KEY ISSUES:
- <issue, one line>
- <issue, one line>
CORRECTED ANSWER: <2-4 sentences>
END"""

juges_prompts = [judge1_prompt,judge2_prompt,judge3_prompt]
def system_prompt_pull(role):
    if isinstance(role ,int):
        return juges_prompts[role%3]
    if role == "res":
        return resp_prompt
    elif role == "pj":
        return presjudge_prompt


def call(model:str,messages:str,options : dict = {"num_ctx":context}):
    if __name__ == "__main__":
        with open(debug_path,'a') as f:
                f.write("#### CALL FUNCTION CALLED INTERNALLY ####\n  call function is called with : \n\n ####model = " + str(model) + "\n\n #### messeges = " + str(messages) + "\n\n#### options =" + str(options)+ "\n\n")
    CONFIG = {
            "model":model,
            "messages": messages,
            "stream":True,
            #"think": True,
            "options":options
        }
    with httpx.stream("POST",URL,json=CONFIG,timeout=None) as r : # r here is just the tokens streaming to us
        for i in r.iter_lines():
            if i != "":
                try:
                    out_token = json.loads(i)["message"]["content"]
                    yield out_token
                except KeyError:
                    yield "\nKey error : the server sent a json wihtout a 'message' or 'content' key. please check logs \n"
                except ValueError:
                    yield "\ntransit error : the server sent a corrumpt/missing frame. please check logs"
                    

if __name__ == "__main__":
    debug_path = DebugFileSetup()
    system_prompt = "" # default system prompt, change it here for permanant changes
    DEFAULT_MODEL = "hf.co/mradermacher/DeepHat-V1-7B-GGUF:IQ4_XS" #default model
    history_disabled = False # history is enabled by default (for UI)
    exit = False # to exit the chat (for UI)
    context = 2048 #default context
    messeges = []  #empty because default system prompt empty (for UI)
        

    if system_prompt != "":# if we changed the default system prompt we change the starting message
        messeges = [{"role":"system","content" : system_prompt}]
        with open(debug_path,'a') as f:
            f.write("1 ## system prompt is set to" + system_prompt + "\n")
    else:
        with open(debug_path,'a') as f:
            f.write("1 ## system prompt is set to default : " + system_prompt + "\n")
    print("Hello and welcome,\n Commands: \n" + " "*5 + "/bye to exit \n"+ " " * 5 + "/sys to edit system prompt (default : empty)\n" + " "*5 + "/context to edit context window ( default : 2048)\n" + " "*5 + "/freez to disable chat history (after this , your future messages are not saved), by default this option is on)\n" + " "*5+"/unfreez to unfreez and resume history logging")

    while not exit:
        print()
        print("user>",end="")
        user_input = input()
        print()
        with open(debug_path,'a') as f:
            f.write(" USER INPUT ###### user input on terminal = " + user_input +" #####\n")
        if user_input.lower().strip() == "/sys": 
            print("new system prompt: ",end="(enter c to cancel) ")
            system_prompt_temp = input()
            if system_prompt_temp != "c": # if user canceled
                if len(messeges) == 0 or messeges[0]["role"] != "system": # if the user edited the system prompt on a fresh run or mid run, we insert the system prompt directly
                    messeges.insert(0,{"role": "system", "content": system_prompt_temp})
                    print("system prompt added")
                    with open(debug_path,'a') as f:
                        f.write("\nmodification ## system prompt added : " + system_prompt_temp + "\n")
                elif  messeges[0]["role"] == "system": # if the user already edited the system prompt before in the run, we remove the old one and insert the new one
                    del messeges[0]
                    messeges.insert(0,{"role": "system", "content": system_prompt_temp})
                    print("system prompt replaced")
                    with open(debug_path,'a') as f:
                        f.write("\nmodification ## old system prompt removed, system prompt added : " + system_prompt_temp + "\n")
        elif user_input.lower().strip() == "/bye" or user_input.lower().strip() == "exit" or user_input.lower().strip() == "bye": #to exit the run 
            print("good bye :)")
            exit = True
            with open(debug_path,'a') as f:
                f.write("\nmodification ## session ended , user exited by command : " + user_input + "\n end of file")
        elif user_input.lower().strip() == "/context": # here we want a positive int strictly
            print("new context window size (press enter or type c to cancel): ",end="")
            context_t = input()
            if context_t == "c" or context_t == "" or context_t == "exit" :
                print("edit cancelled")
            else:
                suceeded = False
                while not suceeded:    
                    try:
                        context = int(context_t)
                        if context > 0:
                            suceeded = True
                            print("context window is now set to " + str(context))
                            with open(debug_path,'a') as f:
                                f.write("\nmodification ## context window changed by user, is set to : " + str(context) + "\n")
                        else:
                            print("new context window size (input must be a whole positive number , press enter or type c to cancel) : ",end="")
                            context_t = input()
                            if context_t == "c" or context_t == "" or context_t == "exit" :
                                print("edit cancelled")
                                suceeded = True
                    except ValueError:
                        print("please enter a positive whole number (press enter or type c to cancel) : ",end="")
                        context_t = input()
                        if context_t == "c" or context_t == "" or context_t == "exit":
                                print("edit cancelled")
                                suceeded = True
        elif user_input.lower().strip() == "/freez":
            history_disabled = True
            print("chat history freezed")
            with open(debug_path,'a') as f:
                f.write("\nmodification ## chat history frozen, model is not seeing history anymore. \n")
                        
        elif user_input.lower().strip() == "/unfreez":
            history_disabled = False
            print("chat history unfreezed")
            with open(debug_path,'a') as f:
                f.write("\nmodification ## chat history unfrozen , model is seeing normal converesation history\n")
        else: #if the user is speaking to the model
            messeges.append({"role": "user", "content": user_input}) # add the user prompt to the bucket
            with open(debug_path,'a') as f:
                f.write("3 ## user prompt appened to messeges , messges list is now : " + str(messeges) + "\n")
            response = "" # initilazation to later append it to the buket
            for i in call(DEFAULT_MODEL,messeges):
                print(i,end="",flush=True)
                response += i
            with open(debug_path,'a') as f:
                f.write("4 ## model constructed response is : ######### \n" + str(response) + "\n\n##########\n \n \n")


            if not history_disabled:
                messeges.append({"role":"assistant","content":response})
            else:
                messeges.pop() # to remove the appended user prompt and get a the template bucket 
            print()