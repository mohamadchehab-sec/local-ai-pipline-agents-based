from terminal_chat import call,system_prompt_pull
from datetime import datetime
from pathlib import Path

DEFAULT_MODEL = "hf.co/mradermacher/DeepHat-V1-7B-GGUF:IQ4_XS" #default model


def DebugFileSetup(): # NO checks , create a txt file "debug_responses2026-05-17---02-01-40.txt" for example
    current_time = datetime.now()
    readable_date = current_time.strftime('%Y-%m-%d---%H-%M-%S')
    debug_path = "Agents_debug_" + readable_date + ".txt"
    debug_file = Path(debug_path)
    debug_file.write_text("DEBUG FILE START\n")
    return debug_path # return the txt file name onl

class Agent:
    def __init__(self,name: str,system_prompt: str,model:str = DEFAULT_MODEL,has_memory : bool = True,options : dict =  {"num_ctx":2048}):
        self.name = name
        self.memory = []
        self.system_prompt = system_prompt
        self.model = model
        self.has_memory = has_memory
        self.options = options
    def prompt(self,prompt : str): # prompt should be only the las one 
        message = [{"role":"system","content":self.system_prompt}]
        message.extend(self.memory)
        message.append({"role":"user","content":prompt})

        response = ''
        for token in call(self.model,message,self.options):
            response += token
        if self.has_memory:
            self.memory.extend([{"role":"user","content":prompt},{"role":"assistant","content":response}])
        return response
    def prompt_stream(self,prompt : str): # prompt should be only the las one 
        message = [{"role":"system","content":self.system_prompt}]
        message.extend(self.memory)
        message.append({"role":"user","content":prompt})

        response = ''
        for token in call(self.model,message,self.options):
            response += token
            yield token
        if self.has_memory:
            self.memory.extend([{"role":"user","content":prompt},{"role":"assistant","content":response}])


responder = Agent('responder',system_prompt_pull("res"),options={"num_ctx": 8192, "temperature": 0.5, "num_predict": 256})

pj = Agent('OUTPUT',system_prompt_pull("pj"),has_memory=False,options={"num_ctx": 4096, "temperature": 0.2, "num_predict": 320, "stop": ["END"]})

debug_path= DebugFileSetup()

num_juges = 5


while True:
    user_input = input("user > ")                                       #user input per run

    with open(debug_path,'a') as f:                                     #debug
        f.write("USER INPUT"+ "#####"*8 + "\n\n" + user_input+"\n"*4)


    print(f"############## {responder.name} #################")          


    responder_response = ''

    for token in responder.prompt_stream(user_input):                   #responder answer construction
        responder_response += token
        print(token , end="" , flush=True)


    print()


    with open(debug_path,'a') as f:                                                         #debug
        f.write("RESPONDER ANSWER" + "#####"*8 + "\n\n" + responder_response + "\n"*4)    


    to_juges = "QUESTION: \n" + user_input + "\n CANDIDATE ANSWER:\n" + responder_response              #prompt to send to each judge


    with open(debug_path,'a') as f:
        f.write("PROMPT SENT TO JUGES " + "#####"*8 + "\n\n" + to_juges + "\n"*4)                       #debug


    juges_answers = []

    for i in range(num_juges):
        print("judge "+str(i+1)+" is running")
        juges_answers.append(Agent('judge'+str(i+1),system_prompt_pull(str(i)),has_memory=False,options={"num_ctx": 4096, "temperature": 0.2, "num_predict": 160, "stop": ["END"]}).prompt(to_juges))




    '''

    judge1 = Agent('judge1',system_prompt_pull("j1"),has_memory=False,options={"num_ctx": 4096, "temperature": 0.2, "num_predict": 160, "stop": ["END"]})
    judge2 = Agent('judge2',system_prompt_pull("j2"),has_memory=False,options={"num_ctx": 4096, "temperature": 0.2, "num_predict": 160, "stop": ["END"]})
    judge3 = Agent('judge3',system_prompt_pull("j3"),has_memory=False,options={"num_ctx": 4096, "temperature": 0.2, "num_predict": 160, "stop": ["END"]})


        print("judge 1 is running")                                                                     #run the judges
        j1_res = judge1.prompt(to_juges)
        print("judge 2 is running")
        j2_res = judge2.prompt(to_juges)
        print("judge 3 is running")
        j3_res = judge3.prompt(to_juges)
    '''

    to_pj = to_juges + "\nPANEL VERDICTS:\n\n"
    for i in juges_answers:
        to_pj += i +"\n\n"

    
    with open(debug_path,'a') as f:                                                                 #debug
        f.write("PJ PROMPT" + "#####"*8 + "\n\n  " + to_pj+"\n"*6)


    print(f"############## {pj.name} #################")


    final_output = ''


    for token in pj.prompt_stream(to_pj):                                                   #send the final constructed prompt to the final judge and print
        final_output += token
        print(token,end="",flush=True)



    with open(debug_path,'a') as f:                                                         #debug
        f.write("FINAL ANSWER" + "#####"*8 + "\n\n" + final_output)