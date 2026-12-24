/* common.h - token codes shared by the DroneScript scanners */
#ifndef COMMON_H
#define COMMON_H
enum token {
  T_EOF=0, T_MISSION=258, T_IF, T_AND, T_OR, T_THEN, T_GOTO, T_ALT, T_LOG, T_LAND, T_RETURN,
  T_IDENT, T_INTEGER, T_DECIMAL, T_TIME, T_STRING, T_RELOP, T_SEMI,
  T_SERIAL, T_ZONE, T_TIMESTAMP, T_ERROR
};
static const char *tok_name(int t){
  static const char *n[]={"MISSION","IF","AND","OR","THEN","GOTO","ALT","LOG","LAND","RETURN",
   "IDENTIFIER","INTEGER","DECIMAL","TIME","STRING","RELOP","SEMI","SERIAL","ZONE","TIMESTAMP","ERROR"};
  return (t>=258 && t<=T_ERROR)? n[t-258] : "EOF";
}
#endif
