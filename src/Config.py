""" Class for grabbing from config file"""
import configparser, os, sys
from pathlib import Path

class Config:
    def __init__(self, config_path:str=None) -> None:

        if not config_path:
            CONFIG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "config.ini")
        else:
            CONFIG_FILE = Path(config_path)
        
        self.config_path = CONFIG_FILE

        self.config = configparser.ConfigParser()
        self.config.read(CONFIG_FILE)

          
    def get_bool(self, section: str, key: str, fallback=False) -> bool:
        return self.config.getboolean(section, key, fallback=fallback)
    
    def get_str(self, section:str , key:str , fallback=None) -> str:
        return self.config.get(section, key, fallback=fallback)
        
    def get_int(self, section:str, key:str, fallback=-1) -> int:
        return self.config.getint(section, key, fallback=fallback)

    #Generate config from template
    def gen(self, template=None):
        #Check if config file exists:
        if not (self.config_path.exists() and self.config_path.is_file()):

            #if is dir, delete it first:
            if self.config_path.is_dir():
                self.config_path.rmdir()

            #Create new config file
            self.config_path.touch() #Create file

            if self.config_path.exists() and self.config_path.is_file():
                print("[+] Created config file")
            else:
                print("[-] ERROR: Unable to create config file")
                sys.exit(1)



